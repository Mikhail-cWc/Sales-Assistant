SPECIAL_SECTIONS = {"частые вопросы", "faq", "вопросы", "важное", "примечания", "полезно знать"}


def parse_node(node):
    node_type = node.get("type")
    result_text = ""
    links = []
    tags = [node_type]  # фиксируем тег по типу блока

    # ---- TEXT ----
    if node_type == "text":
        return {"text": node["text"], "links": [], "tags": tags}

    # ---- LINK ----
    elif node_type == "link":
        url = node["url"]
        inner_parts = [parse_node(c) for c in node["children"]]

        text = "".join(p["text"] for p in inner_parts)
        links.extend([{"text": text, "url": url}])
        return {"text": f"{text}", "links": [{"text": text, "url": url}], "tags": tags}

    # ---- IMAGE ----
    elif node_type == "image":
        alt = node.get("altText", "image")
        text = f"[Изображение: {alt}]"
        return {"text": text, "links": [{"text": text, "url": node["src"]}], "tags": tags}

    # ---- PARAGRAPH / HEADING / LIST ITEM ----
    elif node_type in ("paragraph", "heading", "listitem"):
        children = [parse_node(c) for c in node["children"]]
        text = " ".join(c["text"] for c in children)
        links = [l for c in children for l in c["links"]]
        child_tags = [t for c in children for t in c["tags"]]

        return {"text": text.strip(), "links": links, "tags": tags + child_tags}

    # ---- LIST ----
    elif node_type == "list":
        children = [parse_node(c) for c in node.get("children", [])]
        lines = [f"• {c['text']}" for c in children]
        links = [l for c in children for l in c["links"]]
        child_tags = [t for c in children for t in c["tags"]]

        return {"text": "\n".join(lines), "links": links, "tags": tags + child_tags}

    # ---- ALERT, BOX, ADVICE, NOTE, etc. ----
    elif "children" in node:
        children = [parse_node(c) for c in node["children"]]
        text = " ".join(c["text"] for c in children)
        links = [l for c in children for l in c["links"]]
        child_tags = [t for c in children for t in c["tags"]]

        return {"text": text.strip(), "links": links, "tags": tags + child_tags}
    return {"text": "", "links": [], "tags": tags}


def parse_document(document):
    root = document["contentValue"]["reachEditorState"]["root"]
    document_metadata = {
        "language": document["language"],
        "source": document["slug"],
        "source_url": f"https://seller.wildberries.ru/instructions/ru/ru/material/{document['slug']}",
        "updatedAt": document["updatedAt"],
        "createdAt": document["createdAt"],
    }
    blocks = [
        {
            "type": "heading",
            "tag": "h2",
            "text": document["title"],
            "links": [],
            "tags": ["heading", "text"],
            "metadata": document_metadata,
        },
    ]
    for child in root.get("children", []):
        parsed = parse_node(child)
        text = parsed["text"].strip()
        if not text:
            continue

        block = {
            "type": child.get("type"),
            "tag": child.get("tag"),
            "text": text,
            "links": parsed["links"],
            "tags": list(set(parsed["tags"])),
            "metadata": document_metadata,
        }

        blocks.append(block)

    return blocks


def parse_document(document):
    root = document["contentValue"]["reachEditorState"]["root"]
    document_metadata = {
        "language": document["language"],
        "source": document["slug"],
        "source_url": f"https://seller.wildberries.ru/instructions/ru/ru/material/{document['slug']}",
        "updatedAt": document["updatedAt"],
        "createdAt": document["createdAt"],
    }
    blocks = [
        {
            "type": "heading",
            "tag": "h2",
            "text": document["title"],
            "links": [],
            "tags": ["heading", "text"],
            "metadata": document_metadata,
        },
    ]
    for child in root.get("children", []):
        parsed = parse_node(child)
        text = parsed["text"].strip()
        if not text:
            continue

        block = {
            "type": child.get("type"),
            "tag": child.get("tag"),
            "text": text,
            "links": parsed["links"],
            "tags": list(set(parsed["tags"])),
            "metadata": document_metadata,
        }

        blocks.append(block)

    return blocks
