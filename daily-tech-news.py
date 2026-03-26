#!/usr/bin/env python3
"""
Tarea diaria de noticias tecnológicas y GitHub trending.
Genera un informe Markdown y lo sube al repositorio de noticias.
"""

import json
import subprocess
import os
import sys
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional
import urllib.request
import urllib.error
from html.parser import HTMLParser

# Configuración
WORKSPACE_DIR = Path("/root/.openclaw/workspace")
REPO_DIR = WORKSPACE_DIR / "news"
REPORTS_DIR = REPO_DIR / "reports"
GITHUB_TRENDING_URL = "https://github.com/trending"
MEDIA_URLS = {
    "the_information": "https://www.theinformation.com/",
    "the_rundown": "https://www.therundown.ai/", 
    "the_verge": "https://www.theverge.com/"
}

class GitHubTrendingParser(HTMLParser):
    """Parser básico para extraer repositorios de GitHub Trending."""
    def __init__(self):
        super().__init__()
        self.repos = []
        self.current_repo = {}
        self.in_repo_div = False
        self.in_title = False
        self.in_desc = False
        self.current_data = ""
    
    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        classes = attrs_dict.get('class', '').split()
        
        # GitHub trending: cada repo está en un article con clase Box-row
        if tag == 'article' and 'Box-row' in classes:
            self.in_repo_div = True
            self.current_repo = {}
        
        if self.in_repo_div:
            if tag == 'h2':
                self.in_title = True
            elif tag == 'p' and 'col-9' in classes:
                self.in_desc = True
    
    def handle_endtag(self, tag):
        if tag == 'article' and self.in_repo_div:
            self.in_repo_div = False
            if self.current_repo:
                self.repos.append(self.current_repo.copy())
                self.current_repo = {}
        elif tag == 'h2':
            self.in_title = False
        elif tag == 'p':
            self.in_desc = False
    
    def handle_data(self, data):
        if self.in_title:
            # El título contiene "owner/name"
            if '/' in data.strip():
                self.current_repo['name'] = data.strip()
        elif self.in_desc:
            self.current_repo['description'] = data.strip()

def fetch_url(url: str) -> Optional[str]:
    """Obtiene contenido de una URL usando curl."""
    try:
        # Usar curl para mayor compatibilidad
        result = subprocess.run(
            ["curl", "-s", "-L", "-A", "Mozilla/5.0", url],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            return result.stdout
        else:
            print(f"Error curl: {result.stderr}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"Excepción al obtener {url}: {e}", file=sys.stderr)
        return None

def get_github_trending() -> List[Dict[str, str]]:
    """Obtiene repositorios trending de GitHub."""
    print("Obteniendo GitHub trending...", file=sys.stderr)
    html = fetch_url(GITHUB_TRENDING_URL)
    if not html:
        return []
    
    # Intentar parsear con nuestro parser
    parser = GitHubTrendingParser()
    parser.feed(html)
    
    # Si no se capturaron repos, intentar un enfoque de regex simple
    if not parser.repos:
        print("Parser HTML falló, usando regex de respaldo...", file=sys.stderr)
        return get_github_trending_fallback(html)
    
    # Limitar a 10 repos y limpiar
    repos = []
    for repo in parser.repos[:10]:
        if 'name' in repo and 'description' in repo:
            repos.append({
                'name': repo['name'].strip(),
                'description': repo['description'].strip()
            })
    
    print(f"Encontrados {len(repos)} repositorios trending", file=sys.stderr)
    return repos

def get_github_trending_fallback(html: str) -> List[Dict[str, str]]:
    """Fallback usando regex para extraer repositorios."""
    # Patrón simple: buscar líneas que contengan owner/repo y descripción
    # Esto es muy básico y puede fallar
    repos = []
    
    # Buscar enlaces a repositorios (formato /owner/repo)
    repo_pattern = r'href="/([^/]+/[^"]+)"[^>]*>\s*([^<]+)</a>'
    for match in re.finditer(repo_pattern, html):
        name = match.group(1)
        # Buscar descripción después del nombre (simplificado)
        repos.append({'name': name, 'description': f"Repositorio {name}"})
        if len(repos) >= 10:
            break
    
    return repos

def get_tech_news() -> List[Dict[str, str]]:
    """Obtiene noticias tecnológicas de los medios."""
    print("Obteniendo noticias tecnológicas...", file=sys.stderr)
    news_items = []
    
    # Para cada medio, obtener contenido y extraer titulares
    for media_name, url in MEDIA_URLS.items():
        print(f"  Procesando {media_name}...", file=sys.stderr)
        html = fetch_url(url)
        if not html:
            continue
        
        # Extraer titulares (muy básico - buscar tags h1-h3)
        # Esto es simplificado y debería mejorarse
        headline_pattern = r'<h[1-3][^>]*>(.*?)</h[1-3]>'
        for match in re.finditer(headline_pattern, html, re.IGNORECASE | re.DOTALL):
            headline = re.sub(r'<[^>]+>', '', match.group(1)).strip()
            if headline and len(headline) > 10 and len(headline) < 200:
                # Filtrar titulares irrelevantes
                if any(keyword in headline.lower() for keyword in ['tech', 'ai', 'artificial', 'intelligence', 'google', 'apple', 'microsoft', 'amazon', 'meta', 'twitter', 'x', 'openai', 'github', 'software', 'hardware', 'device', 'phone', 'computer', 'code', 'programming', 'startup', 'funding', 'investment']):
                    news_items.append({
                        'source': media_name,
                        'headline': headline
                    })
                    if len(news_items) >= 15:  # Límite total
                        break
        
        if len(news_items) >= 15:
            break
    
    print(f"Encontradas {len(news_items)} noticias", file=sys.stderr)
    return news_items

def generate_report(github_repos: List[Dict[str, str]], tech_news: List[Dict[str, str]]) -> str:
    """Genera el informe Markdown."""
    today = datetime.now().strftime("%Y-%m-%d")
    
    lines = []
    lines.append(f"# Informe Diario de Tecnología - {today}")
    lines.append("")
    lines.append("## 1. GitHub Trending (Repositorios Destacados)")
    lines.append("")
    
    if github_repos:
        for repo in github_repos:
            name = repo['name']
            desc = repo['description']
            lines.append(f"*   **{name}**: {desc}")
    else:
        lines.append("*No se pudieron obtener repositorios trending.*")
    
    lines.append("")
    lines.append("## 2. Noticias Tecnológicas y de IA (Últimas 24h)")
    lines.append("")
    
    if tech_news:
        # Agrupar por fuente para mejor presentación
        news_by_source = {}
        for news in tech_news:
            source = news['source']
            if source not in news_by_source:
                news_by_source[source] = []
            news_by_source[source].append(news['headline'])
        
        for source, headlines in news_by_source.items():
            source_name = source.replace('_', ' ').title()
            lines.append(f"### {source_name}")
            for headline in headlines[:5]:  # Máximo 5 por fuente
                lines.append(f"*   {headline}")
            lines.append("")
    else:
        lines.append("*No se pudieron obtener noticias tecnológicas.*")
    
    return "\n".join(lines)

def save_and_commit_report(report_content: str) -> bool:
    """Guarda el informe y hace commit al repositorio."""
    try:
        # Asegurar que el directorio reports existe
        REPORTS_DIR.mkdir(exist_ok=True)
        
        # Nombre del archivo
        today = datetime.now().strftime("%Y-%m-%d")
        report_file = REPORTS_DIR / f"report-{today}.md"
        
        # Guardar archivo
        with open(report_file, 'w') as f:
            f.write(report_content)
        
        print(f"Informe guardado en {report_file}", file=sys.stderr)
        
        # Cambiar al directorio del repo
        original_cwd = os.getcwd()
        os.chdir(REPO_DIR)
        
        # Configurar git (asegurar que está configurado)
        subprocess.run(["git", "config", "user.email", "laiaclawsanz@gmail.com"], 
                      capture_output=True, check=False)
        subprocess.run(["git", "config", "user.name", "Laia Claw"], 
                      capture_output=True, check=False)
        
        # Añadir, commit y push
        subprocess.run(["git", "add", str(report_file.relative_to(REPO_DIR))], 
                      capture_output=True, check=True)
        
        commit_msg = f"Actualización informe diario {today}"
        subprocess.run(["git", "commit", "-m", commit_msg], 
                      capture_output=True, check=True)
        
        subprocess.run(["git", "push"], 
                      capture_output=True, check=True)
        
        print("Commit y push realizados exitosamente", file=sys.stderr)
        
        # Volver al directorio original
        os.chdir(original_cwd)
        
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Error en git: {e}", file=sys.stderr)
        print(f"Output: {e.output}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"Error general: {e}", file=sys.stderr)
        return False

def main():
    print(f"Iniciando generación de informe tecnológico a las {datetime.now()}", file=sys.stderr)
    
    # Obtener datos
    github_repos = get_github_trending()
    tech_news = get_tech_news()
    
    # Generar reporte
    report = generate_report(github_repos, tech_news)
    
    # Guardar y hacer commit
    success = save_and_commit_report(report)
    
    if success:
        # Imprimir resumen para Telegram
        today = datetime.now().strftime("%Y-%m-%d")
        summary_lines = []
        summary_lines.append(f"📰 Informe tecnológico del {today} disponible en GitHub.")
        
        # Breve descripción del contenido
        if github_repos:
            repo_names = [repo['name'] for repo in github_repos[:3]]
            summary_lines.append(f"Destacan repositorios como {', '.join(repo_names)}.")
        
        if tech_news:
            news_themes = set()
            for news in tech_news[:5]:
                headline = news['headline'].lower()
                if 'ai' in headline or 'artificial' in headline:
                    news_themes.add("IA")
                elif 'google' in headline or 'apple' in headline:
                    news_themes.add("grandes tecnológicas")
                elif 'startup' in headline or 'funding' in headline:
                    news_themes.add("inversiones")
            
            if news_themes:
                themes_str = ", ".join(sorted(news_themes))
                summary_lines.append(f"Noticias sobre {themes_str}.")
        
        # Enlace directo al archivo
        repo_url = "https://github.com/andreuetsanz/news/blob/main/reports"
        file_url = f"{repo_url}/report-{today}.md"
        summary_lines.append(f"Enlace: {file_url}")
        
        summary = "\n".join(summary_lines)
        sys.stdout.write(summary + "\n")
        print("Informe generado exitosamente", file=sys.stderr)
        return 0
    else:
        print("Error al generar el informe", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())