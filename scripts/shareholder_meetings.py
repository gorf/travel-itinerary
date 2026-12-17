#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""列出指定城市在指定日期召开股东会的 A 股上市公司。

数据源：巨潮资讯网（cninfo）公告检索 + PDF 正文（pdftotext）。
原理：股东会「通知公告」通常在会前 15~45 天发布，正文写明「召开日期时间/召开地点/股权登记日」；
      本脚本按目标日期往前回溯检索通知公告，下载 PDF 抠出这几个字段，
      再按「召开地点含城市名 + 召开日期=目标日期」精确筛选。
      决议公告/法律意见书在会后发布，作为补充来源一并扫描。
输出含股权登记日（现场参会资格的关键日期）。

依赖：Python 3 标准库 + poppler 的 pdftotext（需在系统 PATH 中）。

用法：
  python shareholder_meetings.py --city 潮州 --date 2026-12-05
  python shareholder_meetings.py --city 石家庄 --date 2026-12-01 --lookback 60
  python shareholder_meetings.py --city 济南 --date 2026-12-06 --json
  python shareholder_meetings.py --city 汕头 --date 2026-12-05 --debug
"""

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

CNINFO_QUERY = "http://www.cninfo.com.cn/new/hisAnnouncement/query"
CNINFO_STATIC = "http://static.cninfo.com.cn/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

# 只认通知/决议/法律意见书三类与股东会直接相关的公告，避免误抓
TITLE_MUST = ("股东会", "股东大会")
TITLE_NOTICE = ("关于召开", "通知")
TITLE_RESULT = ("决议公告", "法律意见")

DATE_RE = re.compile(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日")
# 表格里的股权登记日写作 2026/12/14 或 2026-12-14，正文也可能写 2026年12月14日（DATE_RE 覆盖后者）
RECORD_RE = re.compile(r"(\d{4})\s*[/－-]\s*(\d{1,2})\s*[/－-]\s*(\d{1,2})")
TIME_RE = re.compile(r"(\d{1,2})\s*[点:：]\s*(\d{1,2})\s*分?")
PLACE_RE = re.compile(r"(?:现场会议\s*)?召开地点\s*[:：]\s*(.+)")
# 法律意见书：「本次股东会的现场会议于 2026年X月X日 HH:MM 在<地点>如期召开」
# 必须锚定「会议于…在」整句，否则全文首个「在…召开」会误命中正文其他句子
PLACE_IN_RE = re.compile(r"(?:现场)?会议于.{0,60}?在\s*(.{4,120}?)\s*(?:如期召\s*开|召开)")


def log(msg, debug=False):
    if debug:
        print("[debug]", msg, file=sys.stderr)


def http_post(url, data, referer="http://www.cninfo.com.cn/"):
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={
        "User-Agent": UA, "Referer": referer,
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def http_get(url, retries=3):
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "http://www.cninfo.com.cn/"})
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                return resp.read()
        except Exception as e:
            last = e
    raise last


def query_announcements(start, end, city, debug=False):
    """检索沪深两市、标题含城市名的股东会类公告，返回去重后的列表。

    城市名做 searchkey 是关键预筛：股东会公告标题多含地名（公司名或律所名），
    全量拉取会有数百份 PDF、又慢又易被限流；按城市预筛后通常只剩个位数。
    """
    seen, out = set(), []
    for column in ("szse", "sse"):
        page = 1
        while True:
            data = {
                "pageNum": page, "pageSize": 30,
                "column": column, "tabName": "fulltext",
                "plate": "", "searchkey": city, "secid": "",
                "category": "category_gddh_szsh", "trade": "",
                "seDate": "%s~%s" % (start, end),
                "sortName": "", "sortType": "", "isHLtitle": "true",
            }
            try:
                res = http_post(CNINFO_QUERY, data)
            except Exception as e:
                log("query %s page %d failed: %s" % (column, page, e), debug)
                break
            anns = res.get("announcements") or []
            for a in anns:
                if not a.get("adjunctUrl"):
                    continue
                key = a["adjunctUrl"]
                if key in seen:
                    continue
                seen.add(key)
                out.append(a)
            if not res.get("hasMore"):
                break
            page += 1
            if page > 20:  # 保险丝：单市场最多 600 条
                log("page cap reached for %s" % column, debug)
                break
    log("raw announcements: %d" % len(out), debug)
    return out


def clean_title(t):
    return re.sub(r"<em>|</em>", "", t or "")


def pdf_to_text(adjunct_url, pdftotext, workdir, debug=False):
    url = CNINFO_STATIC + adjunct_url
    try:
        payload = http_get(url)
    except Exception as e:
        log("download failed %s: %s" % (url, e), debug)
        return ""
    token = re.sub(r"\W", "_", adjunct_url)[-60:]
    pdf_path = os.path.join(workdir, "gdh_%s.pdf" % token)
    txt_path = os.path.join(workdir, "gdh_%s.txt" % token)
    try:
        with open(pdf_path, "wb") as f:
            f.write(payload)
        subprocess.run([pdftotext, "-layout", pdf_path, txt_path],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        with open(txt_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except Exception as e:
        log("pdftotext failed %s: %s" % (adjunct_url, e), debug)
        return ""
    finally:
        for p in (pdf_path, txt_path):
            try:
                os.remove(p)
            except OSError:
                pass


def extract_record_date(lines, text):
    """抠股权登记日。通知公告正文常写「股权登记日：2026年12月14日」；
    上交所模板则是一行表格「股份类别 股票代码 股票简称 股权登记日」+下一行「A股 688292 浩瀚深度 2026/12/14」。
    两种情况都覆盖；优先取「股权登记日」同一行/紧邻下一行出现的日期，避免误取别的日期。"""
    for i, line in enumerate(lines):
        if "股权登记日" in line:
            # 同一行：股权登记日：2026年12月14日
            m = DATE_RE.search(line) or RECORD_RE.search(line)
            if m:
                return "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))
            # 表格表头：日期在紧邻的下一行（如「A股 688292 浩瀚深度 2026/12/14」）
            for nxt in lines[i + 1:i + 3]:
                m = RECORD_RE.search(nxt) or DATE_RE.search(nxt)
                if m:
                    return "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def extract_meeting(text):
    """从公告正文抠出 (召开日期, 时间, 地点, 股权登记日)。优先取「召开日期时间」行。"""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    date_s, time_s, place_s = None, None, None

    for line in lines:
        if "召开日期时间" in line or "召开的日期时间" in line or "现场会议于" in line or "召开日期" in line:
            m = DATE_RE.search(line)
            if m:
                date_s = "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))
            tm = TIME_RE.search(line)
            if tm:
                time_s = "%02d:%02d" % (int(tm.group(1)), int(tm.group(2)))

    if not date_s:
        m = DATE_RE.search(text)
        if m:
            date_s = "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))

    record_s = extract_record_date(lines, text)

    for line in lines:
        m = PLACE_RE.search(line)
        if m:
            place_s = m.group(1).strip()
            break
    if not place_s:
        # 法律意见书的地点常跨行、且「召开」被排版拆成「召 开」，需归一化后匹配
        flat = re.sub(r"\s+", " ", text)
        m = PLACE_IN_RE.search(flat)
        if m:
            place_s = m.group(1).strip()

    if place_s:
        # 去掉 PDF 排版在汉字之间插入的空格，如「高新 区」「有限 公司」
        place_s = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", place_s)
        place_s = re.sub(r"\s+", " ", place_s).strip()

    return date_s, time_s, place_s, record_s


def main():
    ap = argparse.ArgumentParser(description="列出某城市某日召开股东会的 A 股公司")
    ap.add_argument("--city", required=True, help="城市名，如 潮州 / 石家庄 / 济南（按会议地点匹配）")
    ap.add_argument("--date", required=True, help="目标日期 YYYY-MM-DD")
    ap.add_argument("--lookback", type=int, default=25, help="向前回溯检索天数，默认 25（通知公告一般提前 15~20 天）")
    ap.add_argument("--after", type=int, default=3, help="向后覆盖天数（决议公告补充），默认 3")
    ap.add_argument("--json", action="store_true", help="输出 JSON 而非 markdown 表格")
    ap.add_argument("--debug", action="store_true", help="打印调试信息到 stderr")
    args = ap.parse_args()

    pdftotext = shutil.which("pdftotext")
    if not pdftotext:
        print("错误：未找到 pdftotext。请安装 poppler 并将其 bin 目录加入 PATH。", file=sys.stderr)
        sys.exit(2)

    try:
        target = dt.date.fromisoformat(args.date)
    except ValueError:
        print("错误：--date 需为 YYYY-MM-DD", file=sys.stderr)
        sys.exit(2)

    start = (target - dt.timedelta(days=args.lookback)).isoformat()
    end = (target + dt.timedelta(days=args.after)).isoformat()
    log("window %s ~ %s" % (start, end), args.debug)

    anns = query_announcements(start, end, args.city, args.debug)
    candidates = []
    for a in anns:
        title = clean_title(a.get("announcementTitle"))
        if not any(k in title for k in TITLE_MUST):
            continue
        candidates.append((a, title))
    log("shareholder candidates: %d" % len(candidates), args.debug)

    # 通知公告优先（会前发、信息最准），其次决议/法律意见书
    def rank(pair):
        t = pair[1]
        if any(k in t for k in TITLE_NOTICE):
            return 0
        if any(k in t for k in TITLE_RESULT):
            return 1
        return 2
    candidates.sort(key=rank)

    def process(pair):
        a, title = pair
        text = pdf_to_text(a["adjunctUrl"], pdftotext, tempfile.gettempdir(), args.debug)
        if not text:
            return None
        d, t, place, record = extract_meeting(text)
        if not d or d != args.date:
            return None
        if not place or args.city not in place:
            return None
        pub = dt.datetime.fromtimestamp(a["announcementTime"] / 1000).strftime("%Y-%m-%d") if a.get("announcementTime") else ""
        return {
            "code": a.get("secCode", ""), "name": a.get("secName", ""), "title": title,
            "date": d, "time": t or "—", "place": place, "record_date": record or "—", "publish": pub,
            "url": "http://static.cninfo.com.cn/" + a["adjunctUrl"],
        }

    # 同一场会常有多份公告（通知公告 + 会议资料/法律意见书）。as_completed 返回顺序不定，
    # 故先收集全部，再按「信息完整度 + 通知公告优先」排序，最后按 代码+日期+地点 去重，
    # 确保保留的是含股权登记日/时刻最全的那份（通常即通知公告）。
    collected = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(process, pair) for pair in candidates]
        for fut in as_completed(futures):
            try:
                r = fut.result()
            except Exception as e:
                log("worker failed: %s" % e, args.debug)
                continue
            if r:
                collected.append(r)

    def completeness(r):
        score = 0
        if r.get("record_date") and r["record_date"] != "—":
            score += 2
        if r["time"] != "—":
            score += 2
        if any(k in r.get("title", "") for k in TITLE_NOTICE):
            score += 1
        return -score  # 负号用于升序，完整度高的排前

    collected.sort(key=completeness)
    seen_company, results = set(), []
    for r in collected:
        key = (r["code"], r["date"], r["place"])
        if key in seen_company:
            continue
        seen_company.add(key)
        results.append(r)

    results.sort(key=lambda r: (r["time"], r["name"]))
    meta = {
        "city": args.city, "date": args.date,
        "window": [start, end], "scanned": len(candidates),
        "source": "巨潮资讯网（cninfo）公告 PDF 正文",
        "queried_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    if args.json:
        print(json.dumps({"meta": meta, "results": results}, ensure_ascii=False, indent=2))
        return

    print("## %s %s 上市公司股东会" % (args.city, args.date))
    print()
    print("> 数据源：巨潮资讯网公告 PDF 正文；检索窗口 %s ~ %s；扫描 %d 份候选公告；查询于 %s。"
          % (start, end, len(candidates), meta["queried_at"]))
    print()
    if not results:
        print("**未检索到**当日在%s召开股东会的 A 股公司。" % args.city)
        print()
        print("注意：巨潮全文检索以标题匹配为主，若会议地点在%s但公告标题未含该城市，可能漏检；"
              "请以交易所/上市公司官方公告为准。" % args.city)
        return
    print("| 代码 | 公司 | 时间 | 股权登记日 | 召开地点 | 公告 |")
    print("|------|------|------|------------|----------|------|")
    for r in results:
        place = r["place"].replace("|", "/").replace("\n", " ")
        print("| %s | %s | %s | %s | %s | [PDF](%s) |"
              % (r["code"], r["name"], r["time"], r.get("record_date", "—"), place, r["url"]))
    print()
    print("提示：现场参会通常需为股权登记日在册股东或经公司许可，出行前请先联系公司确认。")


if __name__ == "__main__":
    main()
