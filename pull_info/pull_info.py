#!/usr/bin/env python3
import os
import re
import sys
import yaml
from bs4 import BeautifulSoup

# bottle-key:
#   production:
#     vintage: #
#     producer: #
#   maturation:
#     age: #
#     cask: #
#   bottling:
#     bottler: #
#     batching: # single-cask, small-batch
#     abv: #
#     outturn: #
#     natural_color: #
#     unchillfiltered: #
#     bottling_date: #
#     size: 700
#   marketing:
#     series: #
#     name: #
#     released: #
#     rrp:
#       amount: #
#       currency: EUR   
#   meta:
#     whiskybase_id: #
#     image:
#       url: #
#       source: whiskybase





CANONICAL_RE = re.compile(r'whiskybase\.com/whiskies/whisky/(\d+)')


def wb_id_of(filename):
    """WB id of a saved page: from a '<id>.html' filename, else from its canonical link."""
    m = re.match(r"(\d+)\.html$", os.path.basename(filename))
    if m:
        return m.group(1)
    with open(filename, "r", encoding="utf-8", errors="replace") as f:
        head = f.read(200000)
    m = re.search(r'rel="canonical" href="https://www\.whiskybase\.com/whiskies/whisky/(\d+)', head)
    return m.group(1) if m else None


def parse_whiskybase_html(filename, wb_id, keep_raw=False):
    """-> {wb_id: bottle dict}. keep_raw=True adds '_wb': {label: text} with every
    field of the WB description list (incl. the bottler code in parentheses) and the icons."""

    data = {
        wb_id: {
            "production" : {
                "vintage" : None,
                "producer" : None 
            },
            "maturation" : {
                "age" : None,
                "cask" : None
            },
            "bottling" : {
                "bottler": None,
                "batching": None,
                "abv" : None,
                "outturn": None,
                "natural_color": None,
                "unchillfiltered": None,
                "bottling_date": None,
                "size": 700
            },
            "marketing" : {
                "series" : None,
                "name" : None,
                "released" : None,
                "rrp": {
                    "amount" : None,
                    "currency" : "EUR"
                }       
            },
            "meta": {
                "whiskybase_id": int(wb_id),
                "image": {
                    "url": None,
                    "source": "whiskybase" }
            }
        }        
    }


    with open(filename, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")

    # Find the main whisky description block
    desc_div = soup.find("div", class_="whisky-description")
    if not desc_div:
        print(f"Warning: whisky-description div not found in {filename}")
        return data

    dl = desc_div.find("dl")
    if not dl:
        print(f"Warning: <dl> not found in whisky-description in {filename}")
        return data

    raw = {}
    if keep_raw:
        data[wb_id]["_wb"] = raw
    for dt in dl.find_all("dt"):
        dd = dt.find_next_sibling("dd")
        if not dd:
            continue

        label = dt.get_text(strip=True)
        value = dd.get_text(" ", strip=True)
        raw[label] = value

        # Map labels to your YAML schema
        if label == "Distillery":
            data[wb_id]["production"]["producer"] = value
        elif label == "Bottler":
            data[wb_id]["bottling"]["bottler"] = value.split("(")[0].strip()
        elif label == "Stated Age":
            m = re.search(r"(\d+)", value)
            if m:
                data[wb_id]["maturation"]["age"] = int(m.group(1))
        elif label == "Vintage":
            data[wb_id]["production"]["vintage"] = int(value) if value.isdigit() else (value + " # check!")
        elif label == "Strength":
            try:
                data[wb_id]["bottling"]["abv"] = float(value.replace("%", "").strip())
            except ValueError:  # e.g. "70 (proof)" on old bottles
                data[wb_id]["bottling"]["abv"] = value + " # check!"
        elif label == "Cask Type":
            data[wb_id]["maturation"]["cask"] = value
        elif label == "Number of bottles":
            if value.isdigit():
                data[wb_id]["bottling"]["outturn"] = int(value)
        elif label == "Bottled":
            data[wb_id]["bottling"]["bottling_date"] = value
        elif label == "Size":
            m = re.match(r"\s*([\d.,]+)\s*(ml|cl|ltr|liter|litre|l)\b", value, re.I)
            if m:
                q = float(m.group(1).replace(",", "."))
                u = m.group(2).lower()
                data[wb_id]["bottling"]["size"] = round(q if u == "ml" else q * 10 if u == "cl" else q * 1000)
            else:
                data[wb_id]["bottling"]["size"] = value + " # check!"
        elif label == "Added on":
            data[wb_id]["marketing"]["released"] = value + " # check!"
        elif label == "Bottling series":
            data[wb_id]["marketing"]["series"] = value

    # Find NC / UCF / Single Cask info
    # These images are usually in a <dd> inside whisky-description
    icon_dd = dl.find_all("dd")[-1]  # the last <dd> usually has icons
    if icon_dd:
        for img in icon_dd.find_all("img"):
            if img.get("title"):
                raw.setdefault("icons", []).append(img.get("title"))
            title = img.get("title", "").lower()
            if "uncolored" in title:
                data[wb_id]["bottling"]["natural_color"] = True
            if "non-chill" in title or "non chill" in title:
                data[wb_id]["bottling"]["unchillfiltered"] = True
            if "single cask" in title:
                data[wb_id]["bottling"]["batching"] = "single-cask"
      

    # Find image_id
    image = soup.find("img", src=re.compile(r"-big\.jpg$"))
    if image:
        src = image["src"]
        m = re.search(r"/(\d+)-big\.jpg$", src)
        if m:
            image_id = m.group(1)
            
            # Construct static URL
            wb_id_str = str(wb_id)
            wb_parts = list(wb_id_str)
            if len(wb_parts) < 3:
                # pad with zeros if needed
                wb_parts = ["0"]*(3-len(wb_parts)) + wb_parts
            # first/second/rest
            first = wb_parts[0]
            second = wb_parts[1]
            rest = ''.join(wb_parts[2:])
            url = f"https://static.whiskybase.com/storage/whiskies/{first}/{second}/{rest}/{image_id}-big.jpg"
            data[wb_id]["meta"]["image"]["url"] = url

    return data

def main():
    """pull_info.py                  -> all <id>.html in cwd, writes ./out.yml (original behaviour)
    pull_info.py FILE... [-o OUT] -> the given saved WB pages (any filename), writes OUT (default ./out.yml)"""
    args = sys.argv[1:]
    out = "out.yml"
    if "-o" in args:
        i = args.index("-o")
        out = args[i + 1]
        del args[i:i + 2]
    if args:
        files = args
    else:
        files = [f for f in os.listdir(".") if re.match(r"\d+\.html$", f)]
    all_data = {}

    for file in files:
        wb_id = wb_id_of(file)
        if not wb_id:
            print(f"Warning: no Whiskybase id found in {file}")
            continue
        entry = parse_whiskybase_html(file, wb_id)
        all_data.update(entry)

    # Write YAML
    with open(out, "w", encoding="utf-8") as f:
        yaml.dump(all_data, f, sort_keys=False, allow_unicode=True)

    print(f"Processed {len(all_data)} files. Output written to {out}")

if __name__ == "__main__":
    main()
