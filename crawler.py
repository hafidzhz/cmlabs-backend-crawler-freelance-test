import asyncio
import os
import re
from urllib.parse import urljoin, urlparse
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

def make_absolute(base_url, path):
    if not path: return path
    return urljoin(base_url, path.strip())

async def crawl_site(url, filename):
    print(f"Crawling {url}...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        try:
            await page.goto(url, wait_until="networkidle", timeout=60000)
            
            # Simple scroll
            await page.evaluate("""
                async () => {
                    await new Promise((resolve) => {
                        let totalHeight = 0;
                        let distance = 100;
                        let timer = setInterval(() => {
                            let scrollHeight = document.body.scrollHeight;
                            window.scrollBy(0, distance);
                            totalHeight += distance;
                            if(totalHeight >= scrollHeight){
                                clearInterval(timer);
                                resolve();
                            }
                        }, 100);
                    });
                }
            """)
            
            await asyncio.sleep(5)
            raw_html = await page.content()
            soup = BeautifulSoup(raw_html, 'html.parser')
            
            kill_list = [
                '.block-cookies', '#block-cookies', '.js-accept-cookies',
                '.swal2-container', '.modal-backdrop', '.sp-popup-overlay',
                '.sp-popup-wrapper', '.modal', '[id*="cookie"]', '[class*="cookie"]'
            ]
            for selector in kill_list:
                for match in soup.select(selector):
                    match.decompose()
            
            for text_match in soup.find_all(string=re.compile(r'This website uses cookies', re.I)):
                parent = text_match.find_parent()
                if parent:
                    container = parent.find_parent(['div', 'section', 'header']) or parent
                    container.decompose()
            
            parsed_url = urlparse(url)
            domain_base = f"{parsed_url.scheme}://{parsed_url.netloc}"
            
            # 1. Inject <base> tag
            base_tag = soup.new_tag('base', href=f"{domain_base}/")
            if soup.head:
                soup.head.insert(0, base_tag)

            # 2. Static Path Fix
            def fix_all_urls(root):
                for el in root.find_all(True):
                    for attr in ['src', 'srcset', 'href', 'data-src', 'data-srcset']:
                        if el.has_attr(attr):
                            val = el[attr]
                            if attr in ['srcset', 'data-srcset']:
                                new_srcset = []
                                for part in val.split(','):
                                    part = part.strip()
                                    if not part: continue
                                    sub_parts = part.split(' ')
                                    sub_parts[0] = make_absolute(domain_base, sub_parts[0])
                                    new_srcset.append(' '.join(sub_parts))
                                el[attr] = ', '.join(new_srcset)
                            else:
                                el[attr] = make_absolute(domain_base, val)
                    
                    if el.has_attr('style'):
                        style = el['style']
                        if 'url(' in style:
                            # Using raw string for regex
                            new_style = re.sub(r'url\((["\']?)(/.*?)\1\)', r'url(\1' + domain_base + r'\2\1)', style)
                            el['style'] = new_style
            
            fix_all_urls(soup)
            
            # 3. OMNI-SHIELD REPAIR SCRIPT
            repair_script = soup.new_tag('script')
            repair_script.string = f"""
                (function() {{
                    const DOMAIN_BASE = "{domain_base}";
                    
                    const fixUrl = (url) => {{
                        if (url && url.startsWith('/') && !url.startsWith('//')) {{
                            return DOMAIN_BASE + url;
                        }}
                        return url;
                    }};

                    const fixSrcset = (srcset) => {{
                        if (!srcset) return srcset;
                        return srcset.split(',').map(part => {{
                            const trimmed = part.trim();
                            const subParts = trimmed.split(' ');
                            if (subParts[0]) subParts[0] = fixUrl(subParts[0]);
                            return subParts.join(' ');
                        }}).join(', ');
                    }};

                    const repairElement = (el) => {{
                        ['src', 'srcset', 'data-src', 'data-srcset'].forEach(attr => {{
                            if (el.hasAttribute(attr)) {{
                                const val = el.getAttribute(attr);
                                if (attr.includes('srcset')) {{
                                    const fixed = fixSrcset(val);
                                    if (fixed !== val) el.setAttribute(attr, fixed);
                                }} else {{
                                    const fixed = fixUrl(val);
                                    if (fixed !== val) el.setAttribute(attr, fixed);
                                }}
                            }}
                        }});

                        // Fix background images in inline styles
                        if (el.style && el.style.backgroundImage && el.style.backgroundImage.includes('url("/')) {{
                            const bg = el.style.backgroundImage;
                            // Regex-based background repair to handle various URL formats
                            el.style.backgroundImage = bg.replace(/url\\(["']?\\/(.*?)["']?\\)/, `url("${{DOMAIN_BASE}}/$1")`);
                        }}
                    }};

                    const repairNode = (node) => {{
                        if (!node || !node.querySelectorAll) return;
                        repairElement(node);
                        node.querySelectorAll('img, source, [style*="url("]').forEach(repairElement);
                    }};

                    repairNode(document.documentElement);

                    const observer = new MutationObserver((mutations) => {{
                        mutations.forEach((mutation) => {{
                            if (mutation.type === 'childList') {{
                                mutation.addedNodes.forEach(node => repairNode(node));
                            }} else if (mutation.type === 'attributes') {{
                                repairElement(mutation.target);
                            }}
                        }});
                    }});

                    observer.observe(document.body, {{ 
                        childList: true, 
                        subtree: true, 
                        attributes: true, 
                        attributeFilter: ['src', 'srcset', 'style', 'data-src', 'data-srcset'] 
                    }});

                    document.addEventListener('click', (e) => {{
                        const closeTrigger = e.target.closest('button[aria-label="Close"]') || 
                                             e.target.closest('.swal2-close') ||
                                             e.target.closest('.block-cookies span') ||
                                             e.target.closest('.block-cookies') ||
                                             e.target.closest('.js-close-course-pop') ||
                                             e.target.closest('.course-pop-up');
                        
                        if (closeTrigger) {{
                            const selectors = [
                                '.swal2-container', '.modal', '.modal-backdrop', 
                                '.sp-popup-overlay', '.block-cookies', '.course-pop-up'
                            ];
                            selectors.forEach(s => {{
                                document.querySelectorAll(s).forEach(el => el.remove());
                            }});
                            document.body.classList.remove('modal-open', 'swal2-shown', 'overflow-hidden');
                            document.body.style.overflow = 'auto';
                        }}
                    }});
                }})();
            """
            if soup.body:
                soup.body.append(repair_script)

            os.makedirs("results", exist_ok=True)
            filepath = os.path.join("results", filename)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(soup.prettify())
            
            print(f"Successfully saved {url} to {filepath}")
        except Exception as e:
            print(f"Error crawling {url}: {e}")
        finally:
            await browser.close()

async def main():
    sites = [
        ("https://cmlabs.co", "cmlabs.html"),
        ("https://www.sequence.day", "sequence.html"),
        ("https://www.awwwards.com", "awwwards.html")
    ]
    for url, filename in sites:
        await crawl_site(url, filename)

if __name__ == "__main__":
    asyncio.run(main())
