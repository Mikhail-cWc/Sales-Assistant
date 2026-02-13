import re
import uuid

import tiktoken

ENCODER = tiktoken.encoding_for_model("text-embedding-3-large")


def count_tokens(text: str) -> int:
    return len(ENCODER.encode(text))


def is_section_header(block):
    if block["type"] == "heading" and block.get("tag") in ("h2"):
        return True

    return False


def generate_chunks(blocks):
    chunks = []
    current = None

    for block in blocks:

        if is_section_header(block):
            if current is not None and not current["blocks"]:
                current["section_title"] = block["text"]
                current["metadata"] = block["metadata"]
                continue

            if current is not None:
                chunks.append(current)

            current = {
                "section_title": block["text"],
                "blocks": [],
                "links": [],
                "tags": set(),
                "metadata": block["metadata"],
            }
            continue

        if current is None:
            current = {
                "section_title": "Введение",
                "blocks": [],
                "links": [],
                "tags": set(),
                "metadata": block["metadata"],
            }

        current["blocks"].append(block["text"])
        current["links"].extend(block["links"])
        current["tags"].update(block["tags"])

    if current and current["blocks"]:
        chunks.append(current)

    return chunks


def assemble_chunk_text(chunk):
    lines = []
    lines.append(f"## {chunk['section_title']}")
    lines.append("")
    lines.extend(chunk["blocks"])
    return "\n".join(lines).strip()


def split_into_sentences(text: str):
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in sentences if s.strip()]


def split_chunk_text(text: str, max_tokens: int):
    if count_tokens(text) <= max_tokens:
        return [text]

    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    sub_chunks = []
    current = ""

    for p in paragraphs:
        if count_tokens(current + "\n" + p) > max_tokens:
            if current.strip():
                sub_chunks.append(current.strip())
                current = p
            else:
                # параграф слишком большой → предложения
                sub_chunks.extend(split_large_paragraph(p, max_tokens))
                current = ""
        else:
            current += "\n" + p

    if current.strip():
        sub_chunks.append(current.strip())

    return sub_chunks


def split_large_paragraph(paragraph, max_tokens):
    sentences = split_into_sentences(paragraph)
    sub_chunks = []
    current = ""

    for s in sentences:
        if count_tokens(current + " " + s) > max_tokens:
            if current.strip():
                sub_chunks.append(current.strip())
                current = s
            else:
                # предложение слишком большое → режем по токенам
                sub_chunks.extend(force_token_split(s, max_tokens))
                current = ""
        else:
            current += " " + s

    if current.strip():
        sub_chunks.append(current.strip())

    return sub_chunks


def force_token_split(text, max_tokens):
    tokens = ENCODER.encode(text)
    parts = []

    for i in range(0, len(tokens), max_tokens):
        part_tokens = tokens[i : i + max_tokens]
        parts.append(ENCODER.decode(part_tokens))

    return parts


def merge_small_chunks(chunks, min_chunk_size, max_tokens):
    if not chunks:
        return chunks

    merged = []
    i = 0

    while i < len(chunks):
        current = chunks[i]
        current_tokens = count_tokens(current["text"])

        if current_tokens >= min_chunk_size:
            merged.append(current)
            i += 1
            continue

        if merged:
            prev = merged[-1]
            combined_text = prev["text"] + "\n\n" + current["text"]
            combined_tokens = count_tokens(combined_text)

            # Если склеенный чанк не превышает max_tokens, склеиваем
            if combined_tokens <= max_tokens:
                # Обновляем предыдущий чанк
                merged[-1] = {
                    **prev,
                    "text": combined_text,
                    "tags": list(set(prev["tags"]) | set(current["tags"])),
                    "links": prev["links"] + current["links"],
                }
                i += 1
                continue

        # Пытаемся склеить со следующим чанком
        if i + 1 < len(chunks):
            next_chunk = chunks[i + 1]
            combined_text = current["text"] + "\n\n" + next_chunk["text"]
            combined_tokens = count_tokens(combined_text)

            # Если склеенный чанк не превышает max_tokens, склеиваем
            if combined_tokens <= max_tokens:
                merged.append(
                    {
                        **current,
                        "text": combined_text,
                        "tags": list(set(current["tags"]) | set(next_chunk["tags"])),
                        "links": current["links"] + next_chunk["links"],
                    }
                )
                i += 2  # Пропускаем следующий чанк, так как он уже склеен
                continue

        # Не удалось склеить - оставляем как есть
        merged.append(current)
        i += 1

    return merged


def build_final_chunks(section_chunks, max_tokens, min_chunk_size=250):
    final_chunks = []
    chunk_counter = 0

    for idx, section in enumerate(section_chunks):
        full_text = assemble_chunk_text(section)
        split_parts = split_chunk_text(full_text, max_tokens)
        metadata = {
            "language": section["metadata"]["language"],
            "updatedAt": section["metadata"]["updatedAt"],
            "createdAt": section["metadata"]["createdAt"],
        }
        for sub_idx, part in enumerate(split_parts):
            final_chunks.append(
                {
                    "id": str(uuid.uuid4()),
                    "text": part,
                    "section_title": section["section_title"],
                    "chunk_index": chunk_counter,
                    "source": section["metadata"]["source"],
                    "source_url": section["metadata"]["source_url"],
                    "tags": list(section["tags"]),
                    "links": section["links"],
                    "metadata": metadata,
                }
            )
            chunk_counter += 1

    final_chunks = merge_small_chunks(final_chunks, min_chunk_size, max_tokens)

    for idx, chunk in enumerate(final_chunks):
        chunk["chunk_index"] = idx

    return final_chunks
