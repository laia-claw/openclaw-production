#!/usr/bin/env python3
"""
Script auxiliar para parsear feeds RSS/Atom y devolver JSON.
Uso: parse-rss.py --url URL --source NombreFuente [--max 10]
"""

import json
import sys
import argparse
import xml.etree.ElementTree as ET
import urllib.request
from email.utils import parsedate_to_datetime
from datetime import datetime, timedelta, timezone

def parse_feed(url: str, source_name: str, max_items: int = 10):
    """Parse RSS/Atom feed y devuelve artículos."""
    try:
        # Añadir headers para evitar bloqueos
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as response:
            xml_data = response.read()
    except Exception as e:
        print(f"Error al obtener RSS {url}: {e}", file=sys.stderr)
        return []
    
    try:
        root = ET.fromstring(xml_data)
    except Exception as e:
        print(f"Error parseando XML de {url}: {e}", file=sys.stderr)
        return []
    
    articles = []
    
    # Determinar si es Atom o RSS
    if root.tag.endswith('feed'):  # Atom
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        entries = root.findall('atom:entry', ns)
        for entry in entries:
            title_elem = entry.find('atom:title', ns)
            published_elem = entry.find('atom:published', ns) or entry.find('atom:updated', ns)
            
            if title_elem is not None:
                title = title_elem.text
                pub_date = published_elem.text if published_elem is not None else None
                
                articles.append({
                    'title': title.strip() if title else '',
                    'source': source_name,
                    'published': pub_date
                })
                
                if len(articles) >= max_items:
                    break
    
    elif root.tag.endswith('rss') or root.tag.endswith('RDF'):  # RSS
        # Buscar items
        for item in root.findall('.//item'):
            title_elem = item.find('title')
            pub_date_elem = item.find('pubDate')
            
            if title_elem is not None:
                title = title_elem.text
                pub_date = pub_date_elem.text if pub_date_elem is not None else None
                
                articles.append({
                    'title': title.strip() if title else '',
                    'source': source_name,
                    'published': pub_date
                })
                
                if len(articles) >= max_items:
                    break
    
    return articles

def main():
    parser = argparse.ArgumentParser(description='Parse RSS feed')
    parser.add_argument('--url', required=True, help='URL del feed RSS/Atom')
    parser.add_argument('--source', required=True, help='Nombre de la fuente')
    parser.add_argument('--max', type=int, default=10, help='Máximo de artículos')
    
    args = parser.parse_args()
    
    articles = parse_feed(args.url, args.source, args.max)
    
    # Filtrar artículos de las últimas 24 horas
    filtered = []
    now = datetime.now(timezone.utc)
    for article in articles:
        pub_str = article.get('published')
        if not pub_str:
            # Sin fecha, incluir de todos modos
            filtered.append(article)
            continue
        
        try:
            pub_dt = parsedate_to_datetime(pub_str)
            if (now - pub_dt).total_seconds() <= 24 * 3600:
                filtered.append(article)
        except Exception:
            # Si no se puede parsear, incluir
            filtered.append(article)
    
    # Devolver JSON
    output = {
        'source': args.source,
        'url': args.url,
        'articles': filtered,
        'count': len(filtered),
        'generated_at': now.isoformat()
    }
    
    json.dump(output, fp=sys.stdout, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    main()