"""
Intelligent Web Scraper with LangChain
An agentic web scraper that uses LLMs to extract data from websites into pandas DataFrames
"""

import os
import sys
import re
import json
from typing import List, Dict, Any, Optional, Tuple
from urllib.parse import urljoin, urlparse
import pandas as pd
from bs4 import BeautifulSoup, Tag
import requests
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain.schema import HumanMessage, AIMessage, SystemMessage

# Load environment variables
load_dotenv()


class WebScraperAgent:
    def __init__(self):
        self.model_name = os.getenv('AI_MODEL', 'gpt-5')
        self.llm = self._initialize_llm()
        self.current_url = None
        self.current_soup = None
        self.current_html = None
        self.visited_urls = set()
        self.collected_data = []
        self.extraction_rules = {}  # CSS selectors from LLM
        
    def _initialize_llm(self):
        """Initialize the LLM based on the model name"""
        if 'gpt' in self.model_name.lower():
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                raise ValueError("OPENAI_API_KEY not found in environment variables")
            return ChatOpenAI(
                model=self.model_name, 
                temperature=0, 
                api_key=api_key,
                max_tokens=4096
            )
        elif 'claude' in self.model_name.lower():
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
            return ChatAnthropic(model=self.model_name, temperature=0, api_key=api_key)
        else:
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                raise ValueError("OPENAI_API_KEY not found in environment variables")
            return ChatOpenAI(model="gpt-5", temperature=0, api_key=api_key, max_tokens=4096)
    
    def fetch_page(self, url: str) -> Tuple[bool, str]:
        """Fetch and parse a webpage"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            self.current_url = url
            self.current_html = response.text
            self.current_soup = BeautifulSoup(self.current_html, 'html.parser')
            self.visited_urls.add(url)
            
            # Remove script and style elements for cleaner HTML
            for script in self.current_soup(["script", "style"]):
                script.decompose()
            
            return True, f"Successfully fetched {url}"
        except Exception as e:
            return False, f"Error fetching {url}: {str(e)}"
    
    def analyze_page_with_llm(self) -> Dict:
        """Send HTML to LLM to determine CSS selectors"""
        if not self.current_soup:
            return {"error": "No page loaded"}
        
        # Get a sample of the HTML (first product/item area)
        # Try to find a repeating structure
        body = self.current_soup.body
        if not body:
            return {"error": "No body element found"}
        
        # Find areas with multiple similar elements (likely products)
        potential_containers = []
        for container in body.find_all(['div', 'article', 'li', 'section']):
            # Check if this container has multiple similar children
            children = container.find_all(recursive=False)
            if len(children) >= 3:
                # Check if children are similar (same tag and similar classes)
                first_child = children[0]
                if first_child.name:
                    similar_count = sum(1 for child in children 
                                      if child.name == first_child.name 
                                      and child.get('class') == first_child.get('class'))
                    if similar_count >= 3:
                        potential_containers.append(container)
        
        if not potential_containers:
            # Fallback: just get a chunk of HTML
            html_sample = str(self.current_soup.body)[:15000]
        else:
            # Get the first good container
            html_sample = str(potential_containers[0])[:15000]
        
        # Send to LLM for analysis
        prompt = f"""Analyze this HTML from an e-commerce/listing page and provide CSS selectors to extract ALL product/item data.

HTML Sample (showing product container):
```html
{html_sample}
```

Look for repeating patterns that represent individual products/items. 
Identify the container selector and selectors for ALL available fields within each item.

Return a JSON object with:
1. "container": CSS selector for each product/item container
2. "fields": object with CSS selectors for each field RELATIVE to the container
3. "pagination": CSS selector for next page link (if visible)

Example response:
{{
  "container": "article.product-item",
  "fields": {{
    "title": "h3.product-title",
    "price": "span.price",
    "image": "img.product-image",
    "link": "a.product-link",
    "brand": "span.brand",
    "description": "p.description"
  }},
  "pagination": "a.next-page"
}}

Important: 
- Include ALL fields you can identify, not just basic ones
- Use specific class names and attributes
- Make selectors as specific as possible to avoid ambiguity
- Return ONLY the JSON object"""

        print("\n🤖 Sending HTML to LLM for analysis...")
        
        try:
            response = self.llm.invoke([HumanMessage(content=prompt)])
            response_text = response.content
            
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                print(f"✅ LLM identified selectors: {json.dumps(result, indent=2)}")
                
                # Store the extraction rules
                self.extraction_rules = result
                
                # Count how many items match the container
                if result.get('container'):
                    items = self.current_soup.select(result['container'])
                    result['item_count'] = len(items)
                    print(f"📦 Found {len(items)} items with container selector: {result['container']}")
                
                return result
            else:
                return {"error": f"Could not parse LLM response: {response_text}"}
                
        except Exception as e:
            return {"error": f"LLM analysis failed: {str(e)}"}
    
    def extract_data(self) -> Tuple[bool, List[Dict]]:
        """Extract data using the CSS selectors from LLM"""
        if not self.extraction_rules or not self.current_soup:
            return False, []
        
        container_selector = self.extraction_rules.get('container')
        field_selectors = self.extraction_rules.get('fields', {})
        
        if not container_selector:
            return False, []
        
        # Find all items
        items = self.current_soup.select(container_selector)
        print(f"\n📦 Extracting from {len(items)} items...")
        
        extracted_data = []
        for i, item in enumerate(items):
            data_row = {}
            
            for field_name, selector in field_selectors.items():
                try:
                    # Try to find the element within the item
                    elem = item.select_one(selector)
                    if elem:
                        # Extract based on field type
                        if field_name in ['image', 'img', 'photo']:
                            value = elem.get('src', elem.get('data-src', ''))
                            if value and not value.startswith('http'):
                                value = urljoin(self.current_url, value)
                        elif field_name in ['link', 'url', 'href']:
                            value = elem.get('href', '')
                            if value and not value.startswith('http'):
                                value = urljoin(self.current_url, value)
                        else:
                            value = elem.get_text(strip=True)
                        
                        data_row[field_name] = value
                    else:
                        data_row[field_name] = ""
                except Exception as e:
                    data_row[field_name] = ""
            
            if any(data_row.values()):
                extracted_data.append(data_row)
        
        if extracted_data:
            print(f"✅ Extracted {len(extracted_data)} items")
            if extracted_data:
                # Show first item as sample
                print(f"\n📋 Sample item:")
                for key, value in extracted_data[0].items():
                    print(f"  • {key}: {value[:100] if value else '(empty)'}")
        
        return len(extracted_data) > 0, extracted_data
    
    def detect_and_follow_pagination(self) -> Optional[str]:
        """Detect and return next page URL"""
        if not self.extraction_rules or not self.current_soup:
            return None
        
        pagination_selector = self.extraction_rules.get('pagination')
        if not pagination_selector:
            # Try common pagination patterns
            common_patterns = [
                'a[rel="next"]',
                'a.next',
                'a:contains("Next")',
                'a[aria-label*="Next"]',
                '.pagination a.next'
            ]
            
            for pattern in common_patterns:
                try:
                    elem = self.current_soup.select_one(pattern)
                    if elem and elem.get('href'):
                        return urljoin(self.current_url, elem.get('href'))
                except:
                    continue
        else:
            elem = self.current_soup.select_one(pagination_selector)
            if elem and elem.get('href'):
                return urljoin(self.current_url, elem.get('href'))
        
        return None
    
    def scrape_all_pages(self, max_pages: int = 10) -> Tuple[int, int]:
        """Scrape multiple pages using the same selectors"""
        if not self.extraction_rules:
            return 0, 0
        
        pages_scraped = 1
        total_items = 0
        
        # Extract from current page
        success, data = self.extract_data()
        if success:
            self.collected_data.extend(data)
            total_items += len(data)
        
        # Follow pagination
        for _ in range(max_pages - 1):
            next_url = self.detect_and_follow_pagination()
            
            if next_url and next_url not in self.visited_urls:
                print(f"\n📄 Moving to next page: {next_url}")
                success, msg = self.fetch_page(next_url)
                
                if success:
                    success, data = self.extract_data()
                    if success:
                        self.collected_data.extend(data)
                        total_items += len(data)
                        pages_scraped += 1
                    else:
                        break
                else:
                    break
            else:
                print("📄 No more pages found")
                break
        
        return pages_scraped, total_items
    
    def export_to_csv(self, filename: str = "scraped_data.csv") -> str:
        """Export collected data to CSV"""
        if not self.collected_data:
            return "No data to export"
        
        df = pd.DataFrame(self.collected_data)
        df.to_csv(filename, index=False)
        
        return f"""
✅ Data exported to {filename}

📊 Summary:
- Total items: {len(df)}
- Columns: {', '.join(df.columns)}

Preview:
{df.head().to_string()}
"""
    
    def interactive_workflow(self, url: str):
        """Interactive scraping workflow"""
        print(f"\n🔍 Starting scrape of {url}")
        
        # Step 1: Fetch the page
        success, msg = self.fetch_page(url)
        if not success:
            print(f"❌ {msg}")
            return
        
        print(f"✅ {msg}")
        
        # Step 2: Analyze with LLM
        print("\n🧠 Analyzing page structure with LLM...")
        result = self.analyze_page_with_llm()
        
        if 'error' in result:
            print(f"❌ {result['error']}")
            return
        
        # Step 3: Show detected structure
        print(f"\n📋 Detected structure:")
        print(f"  • Container: {result.get('container')}")
        print(f"  • Items found: {result.get('item_count', 0)}")
        print(f"  • Fields detected:")
        for field, selector in result.get('fields', {}).items():
            print(f"    - {field}: {selector}")
        
        if result.get('pagination'):
            print(f"  • Pagination: {result.get('pagination')}")
        
        # Step 4: Ask about pages
        print("\n🔢 How many pages to scrape?")
        print("  1) Just this page")
        print("  2) First 5 pages")
        print("  3) First 10 pages")
        print("  4) All available (max 50)")
        
        choice = input("\nYour choice (1-4): ").strip()
        
        if choice == '1':
            max_pages = 1
        elif choice == '2':
            max_pages = 5
        elif choice == '3':
            max_pages = 10
        else:
            max_pages = 50
        
        # Step 5: Scrape
        print(f"\n⚙️ Scraping {max_pages} page(s)...")
        pages, items = self.scrape_all_pages(max_pages)
        
        print(f"\n✅ Scraped {pages} pages, collected {items} items")
        
        # Step 6: Export
        if self.collected_data:
            print("\n💾 Export to CSV? (y/n)")
            if input().strip().lower() in ['y', 'yes']:
                result = self.export_to_csv()
                print(result)
    
    def run(self):
        """Main CLI interface"""
        print("\n🤖 Intelligent Web Scraper")
        print(f"Using model: {self.model_name}")
        print("-" * 50)
        print("This scraper uses LLM to analyze HTML and generate CSS selectors.")
        print("Just paste a URL to get started!")
        print("\nCommands: exit, export, clear")
        print("-" * 50)
        
        while True:
            try:
                user_input = input("\n👤 You: ").strip()
                
                if user_input.lower() in ['exit', 'quit']:
                    print("👋 Goodbye!")
                    break
                
                if user_input.lower() == 'export':
                    print(self.export_to_csv())
                    continue
                    
                if user_input.lower() == 'clear':
                    self.collected_data = []
                    self.extraction_rules = {}
                    print("✅ Data cleared")
                    continue
                
                # Check for URL
                if user_input.startswith('http'):
                    self.interactive_workflow(user_input)
                else:
                    print("Please enter a valid URL starting with http:// or https://")
                    
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")


def main():
    try:
        scraper = WebScraperAgent()
        scraper.run()
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()