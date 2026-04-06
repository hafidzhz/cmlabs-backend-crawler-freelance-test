# CMLabs Web Crawler - Project Documentation

A Python-based web crawler designed to capture modern websites (SPA, SSR, and PWA) and preserve their visual and interactive state in local HTML files.

## 🛠 Project Strategy & Flow

To ensure the captured pages look and behave correctly even when opened locally, the crawler follows this general flow:

### 1. Browser-Level Rendering (Playwright)
Modern sites (React, Next.js, etc.) require JavaScript to render their content.
- The crawler uses **Playwright (Chromium)** to launch a real browser.
- It navigates to the URL and **auto-scrolls** to the bottom of the page; this triggers lazy-loading for images and the injection of dynamic components.

### 2. Static HTML Cleanup (BeautifulSoup)
Once the page is fully rendered, the HTML code is extracted and processed:
- **Base Tag Injection**: A `<base>` tag is added to the `<head>` to ensure relative assets (like fonts) load from the original domain.
- **Static Popup Removal**: Any captured popups or cookie banners are removed from the HTML code before saving. This prevents "double popups" when the site's original JavaScript tries to recreate them during local viewing.
- **URL Path Repair**: The script converts all relative `src`, `srcset`, and `style` (background-image) paths into absolute URLs pointing back to the live site.

### 3. Client-Side Repair Script (Injected JS)
Directly in the saved HTML, a small repair script is added to handle two critical tasks:
- **Dynamic URL Fixing (MutationObserver)**: Original site scripts (hydration) often try to overwrite healthy absolute URLs with broken relative paths. This observer watches for those changes and instantly restores the absolute URLs.
- **Interactive Fallbacks**: Event listeners are added to common "Close" and "Accept" buttons (like cookie banners or modals) to ensure they can still be dismissed even if the original site's JavaScript is broken locally.

### 4. Local Preview Server
Due to browser security restrictions, opening HTML files via `file://` often blocks JavaScript and network requests. A simple **Local HTTP Server (`server.py`)** is included to serve the `results/` folder on `localhost:8000`, bypassing these restrictions for a perfect preview.

---

## 📥 Installation & Setup

1. **Install Python dependencies**:
   ```bash
   pip install playwright beautifulsoup4
   ```

2. **Install Playwright Browsers**:
   ```bash
   playwright install chromium
   ```

---

## 🖥 How to Run

1. **Crawl the Sites**:
   ```bash
   python crawler.py
   ```
   *This captures `cmlabs.co`, `sequence.day`, and `awwwards.com` into the `results/` folder.*

2. **Server for Preview**:
   ```bash
   python server.py
   ```
   *Visit the pages at `http://localhost:8000/`.*
