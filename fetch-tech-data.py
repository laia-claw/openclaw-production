#!/usr/bin/env python3
"""
Script para obtener datos diarios de tecnología:
- GitHub trending repos
- Noticias de The Verge, The Information, The Rundown
Devuelve JSON para ser procesado por el agente.
"""

import json
import sys
import subprocess
import re
import xml.etree.ElementTree as ET
import urllib.request
from email.utils import parsedate_to_datetime
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any

# Configuración
GITHUB_TRENDING_URL = "https://github.com/trending"
THE_VERGE_RSS = "https://www.theverge.com/rss/index.xml"
THE_INFORMATION_RSS = "https://www.theinformation.com/feed"
THE_RUNDOWN_URL = "https://www.therundown.ai/"

def fetch_url(url: str) -> str:
    """Obtiene contenido de una URL usando curl."""
    try:
        result = subprocess.run(
            ["curl", "-s", "-L", "-A", "Mozilla/5.0", url],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            return result.stdout
        else:
            print(f"Error curl para {url}: {result.stderr}", file=sys.stderr)
            return ""
    except Exception as e:
        print(f"Excepción al obtener {url}: {e}", file=sys.stderr)
        return ""

def get_github_trending() -> List[Dict[str, str]]:
    """Obtiene repositorios trending de GitHub."""
    print("Obteniendo GitHub trending...", file=sys.stderr)
    html = fetch_url(GITHUB_TRENDING_URL)
    if not html:
        return []
    
    # Buscar repositorios en el HTML - enfoque regex simple
    # Los repos aparecen como <h2><a href="/owner/repo">owner/repo</a></h2>
    repos = []
    
    # Patrón para encontrar enlaces a repositorios
    # Busca <a href="/owner/repo"> y extrae el texto
    pattern = r'<a[^>]*href="/([^/]+/[^"]+)"[^>]*>([^<]+)</a>'
    
    # También necesitamos descripción: <p class="col-9 color-fg-muted my-1 pr-4">
    desc_pattern = r'<p[^>]*class="[^"]*col-9[^"]*"[^>]*>([^<]+)</p>'
    
    # Encontrar todas las coincidencias de enlaces que parecen repos
    for match in re.finditer(pattern, html):
        repo_path = match.group(1)
        repo_name = match.group(2)
        
        # Verificar que sea un repositorio (owner/repo)
        if '/' in repo_name and repo_name == repo_path:
            # Buscar descripción después de este punto
            # Esto es simplificado; en realidad necesitaríamos un parser más robusto
            repos.append({
                'name': repo_name,
                'description': f"Repositorio {repo_name}"
            })
            if len(repos) >= 15:
                break
    
    # Si no encontramos con ese patrón, intentar extraer del markdown generado
    if len(repos) < 5:
        # Enfoque alternativo: buscar elementos article con clase Box-row
        box_row_pattern = r'<article[^>]*class="[^"]*Box-row[^"]*"[^>]*>(.*?)</article>'
        for match in re.finditer(box_row_pattern, html, re.DOTALL):
            article = match.group(1)
            # Extraer nombre del repo
            name_match = re.search(r'href="/([^/]+/[^"]+)"', article)
            if name_match:
                repo_name = name_match.group(1)
                # Extraer descripción
                desc_match = re.search(r'<p[^>]*>(.*?)</p>', article, re.DOTALL)
                desc = desc_match.group(1).strip() if desc_match else f"Repositorio {repo_name}"
                # Limpiar HTML de la descripción
                desc = re.sub(r'<[^>]+>', '', desc)
                repos.append({
                    'name': repo_name,
                    'description': desc[:200]  # Limitar longitud
                })
                if len(repos) >= 10:
                    break
    
    print(f"Encontrados {len(repos)} repositorios", file=sys.stderr)
    return repos[:10]  # Limitar a 10

def parse_rss_feed(url: str, source_name: str, max_items: int = 10) -> List[Dict[str, str]]:
    """Parse RSS/Atom feed y devuelve artículos recientes."""
    print(f"Parseando RSS de {source_name}...", file=sys.stderr)
    try:
        with urllib.request.urlopen(url) as response:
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
                if published_elem is not None:
                    pub_date = published_elem.text
                else:
                    pub_date = None
                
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
    
    print(f"Encontrados {len(articles)} artículos de {source_name}", file=sys.stderr)
    return articles

def get_the_rundown_news() -> List[Dict[str, str]]:
    """Obtiene noticias de The Rundown (sin RSS, parseo básico)."""
    print("Obteniendo The Rundown...", file=sys.stderr)
    html = fetch_url(THE_RUNDOWN_URL)
    if not html:
        return []
    
    # Extraer titulares - buscar tags h1-h3
    articles = []
    headline_pattern = r'<h[1-3][^>]*>(.*?)</h[1-3]>'
    
    for match in re.finditer(headline_pattern, html, re.IGNORECASE | re.DOTALL):
        headline = re.sub(r'<[^>]+>', '', match.group(1)).strip()
        if headline and len(headline) > 10 and len(headline) < 200:
            # Filtrar por palabras clave tecnológicas
            tech_keywords = ['ai', 'artificial intelligence', 'tech', 'startup', 'funding', 
                            'google', 'apple', 'microsoft', 'amazon', 'meta', 'openai',
                            'github', 'software', 'hardware', 'llm', 'machine learning']
            
            headline_lower = headline.lower()
            if any(keyword in headline_lower for keyword in tech_keywords):
                articles.append({
                    'title': headline,
                    'source': 'The Rundown',
                    'published': None
                })
                if len(articles) >= 8:
                    break
    
    print(f"Encontrados {len(articles)} artículos de The Rundown", file=sys.stderr)
    return articles

def filter_recent_articles(articles: List[Dict[str, str]], hours: int = 24) -> List[Dict[str, str]]:
    """Filtra artículos de las últimas N horas."""
    if not articles:
        return []
    
    filtered = []
    now = datetime.now(timezone.utc)
    
    for article in articles:
        pub_str = article.get('published')
        if not pub_str:
            # Si no hay fecha, asumir reciente (para The Rundown)
            filtered.append(article)
            continue
        
        try:
            pub_dt = parsedate_to_datetime(pub_str)
            if (now - pub_dt).total_seconds() <= hours * 3600:
                filtered.append(article)
        except Exception:
            # Si no se puede parsear, incluir de todos modos
            filtered.append(article)
    
    return filtered

def main():
    """Función principal que devuelve JSON con todos los datos."""
    print("Iniciando recopilación de datos tecnológicos...", file=sys.stderr)
    
    # Obtener datos
    github_repos = get_github_trending()
    
    # Obtener noticias de RSS
    verge_articles = parse_rss_feed(THE_VERGE_RSS, "The Verge", max_items=15)
    info_articles = parse_rss_feed(THE_INFORMATION_RSS, "The Information", max_items=15)
    rundown_articles = get_the_rundown_news()
    
    # Combinar y filtrar artículos recientes (últimas 24h)
    all_articles = verge_articles + info_articles + rundown_articles
    recent_articles = filter_recent_articles(all_articles, hours=24)
    
    # Preparar resultado
    result = {
        'github_trending': github_repos,
        'tech_news': recent_articles,
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'counts': {
            'github_repos': len(github_repos),
            'tech_news': len(recent_articles),
            'sources': {
                'The Verge': len([a for a in recent_articles if a['source'] == 'The Verge']),
                'The Information': len([a for a in recent_articles if a['source'] == 'The Information']),
                'The Rundown': len([a for a in recent_articles if a['source'] == 'The Rundown'])
            }
        }
    }
    
    # Imprimir JSON a stdout
    json.dump(result, fp=sys.stdout, indent=2, ensure_ascii=False)
    print("\n", file=sys.stderr)

if __name__ == "__main__":
    main()