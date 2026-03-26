#!/usr/bin/env python3
import xml.etree.ElementTree as ET
import urllib.request
from email.utils import parsedate_to_datetime
from datetime import datetime, timedelta, timezone

# Fetch The Verge RSS
url = "https://www.theverge.com/rss/index.xml"
with urllib.request.urlopen(url) as response:
    xml_data = response.read()

# Parse XML
root = ET.fromstring(xml_data)

# Namespace
ns = {'atom': 'http://www.w3.org/2005/Atom'}

# Get current time and 24h ago
now = datetime.now(timezone.utc)
one_day_ago = now - timedelta(days=1)

print(f"Now (UTC): {now}")
print(f"24h ago: {one_day_ago}")
print()

# Find entries
count = 0
for entry in root.findall('atom:entry', ns):
    title_elem = entry.find('atom:title', ns)
    published_elem = entry.find('atom:published', ns)
    if title_elem is not None and published_elem is not None:
        title = title_elem.text
        published_str = published_elem.text
        try:
            published_dt = parsedate_to_datetime(published_str)
        except Exception:
            continue
        
        if published_dt >= one_day_ago:
            print(f"Title: {title}")
            print(f"Published: {published_dt}")
            print(f"Age: {(now - published_dt).total_seconds() / 3600:.1f} hours")
            print()
            count += 1
            if count >= 5:
                break

print(f"Total recent entries: {count}")