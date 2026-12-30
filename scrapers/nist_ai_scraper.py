import logging
import re
from urllib.parse import urljoin

from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)

class NISTAIScraper(BaseScraper):
    """Scraper for the NIST AI Risk Management Framework."""
    
    def __init__(self):
        super().__init__(
            source_id="nist_ai",
            source_name="NIST AI Risk Management Framework",
            base_url="https://www.nist.gov/itl/ai-risk-management-framework"
        )
        self.rm_url = "https://airc.nist.gov/airmf-resources/airmf/5-sec-core/"
        self.playbook_url = "https://airc.nist.gov/airmf-resources/playbook/"
        
    def scrape(self):
        """Scrape NIST AI Risk Management Framework information."""
        results = {
            "overview": self.scrape_overview(),
            "core_framework": self.scrape_core_framework(),
            "resources": self.scrape_resources(),
            "news": self.scrape_news()
        }
        
        # Save the combined results
        self.save_data(results, "nist_ai_combined.json")
        return results
    
    def scrape_overview(self):
        """Scrape the overview information from the main page."""
        logger.info("Scraping NIST AI RMF overview")
        
        response = self.fetch_url(self.base_url)
        soup = self.parse_html(response.text)
        
        # Save raw HTML
        self.save_raw_html(response.text, self.base_url)
        
        overview = {}
        
        # Extract title
        title_elem = soup.select_one("h1")
        if title_elem:
            overview["title"] = title_elem.get_text(" ", strip=True)
        
        # Extract description (the paragraphs in the page's text blocks)
        paras = [p.get_text(" ", strip=True) for p in soup.select(".text-long p")]
        overview["description"] = "\n\n".join(p for p in paras if p)
        
        # Extract publication date if available
        date_area = soup.select_one(".display-date, .published-date")
        if date_area:
            overview["publication_date"] = date_area.get_text(strip=True)
            
        return overview
    
    def scrape_core_framework(self):
        """Scrape the AI Risk Management Framework core information."""
        logger.info("Scraping NIST AI RMF core framework")
        
        response = self.fetch_url(self.rm_url)
        soup = self.parse_html(response.text)
        
        # Save raw HTML
        self.save_raw_html(response.text, self.rm_url)
        
        framework = {
            "functions": [],
            "categories": [],
            "subcategories": []
        }
        
        def split_label(cell):
            """Split "Govern 1.1: Legal and..." into its label and description."""
            label, _, description = " ".join(cell.get_text().split()).partition(":")
            return label.strip(), description.strip()
        
        # One heading per function ("5.1 Govern"), then a table of its categories
        for table in soup.select("table.rmf-table"):
            heading = table.find_previous("h2")
            function = heading.get_text(" ", strip=True).split()[-1]
            intro = heading.find_next("p")
            description = " ".join(intro.get_text().split())
            if description.endswith(":"):
                # The sentence carries on as a list
                items = intro.find_next("ul").select("li")
                description += " " + " ".join(" ".join(i.get_text().split()) for i in items)
            framework["functions"].append({
                "name": function,
                "description": description
            })
            
            category = None
            for cell in table.select("th[scope=rowgroup], th[scope=row]"):
                name, description = split_label(cell)
                if cell["scope"] == "rowgroup":
                    category = name
                    framework["categories"].append({
                        "function": function,
                        "name": name,
                        "description": description
                    })
                else:
                    framework["subcategories"].append({
                        "function": function,
                        "category": category,
                        "name": name,
                        "description": description
                    })
        
        if not framework["functions"]:
            raise ValueError(f"No framework tables found on {self.rm_url}")
        
        return framework
    
    def scrape_resources(self):
        """Scrape resources from the Resources page."""
        logger.info("Scraping NIST AI RMF resources")
        
        response = self.fetch_url(self.playbook_url)
        soup = self.parse_html(response.text)
        
        # Save raw HTML
        self.save_raw_html(response.text, self.playbook_url)
        
        resources = []
        
        # Extract main content
        main_content = soup.select_one("#main-content")
        
        # Find all links in the content area
        links = main_content.select("a")
        for link in links:
            href = link.get('href', '')
            text = " ".join(link.get_text().split())
            
            # Skip empty, same-page or contact links
            if not href or not text or re.search(r'^(#|javascript:|mailto:|tel:)', href) or len(text) < 3:
                continue
                
            # Make sure URL is absolute
            if not href.startswith(('http://', 'https://')):
                href = urljoin(self.playbook_url, href)
                
            # Try to determine resource type
            resource_type = "Other"
            if re.search(r'\.(pdf|doc|docx)$', href, re.IGNORECASE):
                resource_type = "Document"
            elif re.search(r'playbook|guidance|guide', text, re.IGNORECASE):
                resource_type = "Guide"
            elif re.search(r'tool|software|assessment', text, re.IGNORECASE):
                resource_type = "Tool"
                
            resources.append({
                "title": text,
                "url": href,
                "type": resource_type
            })
            
        return resources
    
    def scrape_news(self):
        """Scrape news and updates related to the AI RMF."""
        logger.info("Scraping NIST AI RMF news")
        
        response = self.fetch_url(self.base_url)
        soup = self.parse_html(response.text)
        
        news_items = []
        
        # Look for news items
        news_sections = soup.select(".news-item, .usa-card, article")
        
        for item in news_sections:
            news_item = {}
            
            # Extract title
            title_elem = item.select_one("h2, h3, .title")
            if title_elem:
                news_item["title"] = title_elem.get_text(strip=True)
            else:
                continue  # Skip items without title
            
            # Extract date
            date_elem = item.select_one(".date, .published-date, time")
            if date_elem:
                news_item["date"] = date_elem.get_text(strip=True)
            
            # Extract description
            desc_elem = item.select_one("p, .description, .summary, .text-with-summary")
            if desc_elem:
                news_item["description"] = desc_elem.get_text(strip=True)
            
            # Extract link
            link_elem = item.select_one("a")
            if link_elem and link_elem.get('href'):
                href = link_elem.get('href')
                if not href.startswith(('http://', 'https://')):
                    href = urljoin(self.base_url, href)
                news_item["url"] = href
            
            news_items.append(news_item)
            
        return news_items

def run_scraper():
    """Run the NIST AI RMF scraper."""
    scraper = NISTAIScraper()
    return scraper.run_scraper()
