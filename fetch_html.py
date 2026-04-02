import urllib.request

with urllib.request.urlopen("https://www.petrolprices.com/") as response:
    html = response.read().decode('utf-8')
    with open("full_html.html", "w", encoding="utf-8") as f:
        f.write(html)