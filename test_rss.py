#!/usr/bin/env python3
import xml.etree.ElementTree as ET
import urllib.request
from datetime import datetime, timedelta
import dateutil.parser

# Fetch The Verge RSS
url = "https://www.theverge.com/rss/index.xml"
with urllib.request.urlopen(url) as response:
    xml_data = response.read()

# Parse XML
root = ET.fromstring(xml_data)

# Namespace
ns = {'atom': 'http://www.w3.org/2005/Atom'}

# Find entries
for entry in root.findall('atom:entry', ns):
    title_elem = entry.find('atom:title', ns)
    published_elem = entry.find('atom:published', ns)
    if title_elem is not None and published_elem is not None:
        title = title_elem.text
        published = published_elem.text
        print(f"Title: {title}")
        print(f"Published: {published}")
        print()