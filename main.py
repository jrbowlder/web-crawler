import sys
import asyncio
from crawl import get_html, crawl_page, crawl_site_async
from json_report import write_json_report

async def main():

    if len(sys.argv) < 4:
        print("4 arguments required: script, URL, max_concurrency, and max_pages.")
        sys.exit(1)
    if len(sys.argv) > 4:
        print("too many arguments provided")
        sys.exit(1)
    converted_arg_3 = int(sys.argv[2])
    converted_arg_4 = int(sys.argv[3])
    
    BASE_URL = sys.argv[1]
    #print(f"starting crawl of: {BASE_URL}")

    page_data = await crawl_site_async(BASE_URL, converted_arg_3, converted_arg_4)
    
   # for page in page_data.values():
   #     if page:
   #         print(f"Found {len(page['outgoing_links'])} links and {len(page['image_urls'])} images on {page['url']}")
   #     else:
   #         continue

    write_json_report(page_data)

    


if __name__ == "__main__":
    asyncio.run(main())
