import html
import logging
import re

from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)

class NAIIAScraper(BaseScraper):
    """Scraper for the National Artificial Intelligence Initiative Act.

    The Act is Division E of Public Law 116-283, so this reads the enacted text
    from govinfo.gov. (ai.gov/naiia, the page used before, no longer exists.)
    """
    
    def __init__(self):
        super().__init__(
            source_id="naiia",
            source_name="National Artificial Intelligence Initiative Act",
            base_url="https://www.govinfo.gov/content/pkg/PLAW-116publ283/html/PLAW-116publ283.htm"
        )
        self.pdf_url = "https://www.congress.gov/116/plaws/publ283/PLAW-116publ283.pdf"
        
    def scrape(self):
        """Scrape the Act's text and split it into sections."""
        page = self.fetch_url(self.base_url).text
        division = self.extract_division(page)
        self.save_raw_html(f"<pre>{html.escape(division)}</pre>", self.base_url)
        
        sections = self.parse_sections(division)
        results = {
            "overview": self.build_overview(page, sections),
            "sections": sections,
            "key_provisions": self.find_key_provisions(sections),
            "related_resources": [
                {"title": "Public Law 116-283, full text", "url": self.base_url},
                {"title": "Public Law 116-283, PDF", "url": self.pdf_url}
            ]
        }
        
        # Save the combined results
        self.save_data(results, "naiia_combined.json")
        return results
    
    def extract_division(self, page):
        """Return the plain text of Division E, without margin notes or page marks."""
        text = html.unescape(page)
        text = re.sub(r'<<NOTE:.*?>>\s*', '', text, flags=re.DOTALL)
        text = re.sub(r'\n*\[\[Page [^\]]*\]\]\n*', '\n', text)
        # Rejoin words hyphenated across lines, and use plain quotation marks
        text = re.sub(r'(?<=\w)-\n\s*(?=\w)', '-', text)
        text = text.replace("``", '"').replace("''", '"')
        
        # The table of contents names the division too; its text starts at "SEC. 5001."
        match = re.search(r'^SEC\. 5001\..*?(?=^ *DIVISION F--)', text, re.DOTALL | re.MULTILINE)
        if not match:
            raise ValueError(f"Division E not found in {self.base_url}")
        return match.group(0)
    
    def parse_sections(self, division):
        """Split the division into its sections."""
        sections = []
        for block in re.split(r'^(?=SEC\. 5\d{3}\.)', division, flags=re.MULTILINE):
            if not block.strip():
                continue
            # A title's heading and contents list follow the last section before it
            block = re.split(r'^ *TITLE L[IVX]*--', block, flags=re.MULTILINE)[0]
            heading, _, body = block.partition("\n\n")
            sections.append({
                "title": re.sub(r'\s+', ' ', heading).strip(),
                "content": re.sub(r'\s+', ' ', body).strip()
            })
        return sections
    
    def build_overview(self, page, sections):
        """Describe the Act using its own statement of purposes (section 5101(a))."""
        overview = {"title": "National Artificial Intelligence Initiative Act of 2020"}
        
        for section in sections:
            if section["title"].startswith("SEC. 5101."):
                overview["description"] = section["content"].split(" (b) ")[0]
        
        date_match = re.search(r'Approved (\w+ \d+, \d{4})\.', page)
        if date_match:
            overview["enactment_date"] = date_match.group(1)
        
        return overview
    
    def find_key_provisions(self, sections):
        """Pick out the sentences that direct someone to set up or do something."""
        pattern = re.compile(r'\bshall (?:establish|create|develop|implement|carry out|support)\b')
        provisions = []
        for section in sections:
            for sentence in re.split(r'(?<=[.;])\s+(?=\(|[A-Z])', section["content"]):
                if pattern.search(sentence):
                    provisions.append(sentence)
        return provisions

def run_scraper():
    """Run the NAIIA scraper."""
    scraper = NAIIAScraper()
    return scraper.run_scraper()
