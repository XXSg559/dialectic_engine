# render.py
import markdown as md_lib

_NEWSPAPER_CSS = """
body {
    font-family: Georgia, 'Times New Roman', serif;
    max-width: 860px;
    margin: 0 auto;
    padding: 2em 3em;
    background: #faf9f6;
    color: #1a1a1a;
    line-height: 1.75;
}
h1 {
    font-size: 2.4em;
    font-weight: bold;
    border-bottom: 3px double #1a1a1a;
    padding-bottom: 0.3em;
    margin-bottom: 0.2em;
    letter-spacing: -0.02em;
}
h2 {
    font-size: 1.4em;
    border-bottom: 1px solid #aaa;
    padding-bottom: 0.2em;
    margin-top: 2em;
    font-variant: small-caps;
}
h3 {
    font-size: 1.1em;
    margin-top: 1.5em;
    font-style: italic;
    font-weight: normal;
}
p {
    text-align: justify;
    margin: 0.8em 0;
}
hr {
    border: none;
    border-top: 1px solid #ccc;
    margin: 2em 0;
}
strong { font-weight: bold; }
"""

def markdown_to_html(markdown_text: str, title: str = "辩证分析") -> str:
    """将 markdown 文本转换为带报纸排版样式的完整 HTML 文档。"""
    body = md_lib.markdown(markdown_text, extensions=["extra"])
    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>{_NEWSPAPER_CSS}
    </style>
</head>
<body>
{body}
</body>
</html>"""
