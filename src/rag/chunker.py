from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

@dataclass
class DocumentChunk:
    chunk_id: str
    doc_id: str
    title: str
    heading: str
    text: str
    source: str
    chunk_index: int

def split_text_with_overlap(text: str, 
                            chunk_size: int = 800, 
                            chunk_overlap: int = 120
) -> list[str]:
    '''Split long text into overlapping character-based chunks'''

    text = text.strip()

    if not text:
        return []

    if chunk_overlap >= chunk_size:
        raise ValueError("Chunk overlap must be less than chunk size")
    
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        if end < len(text):
            paragragh_break = text.rfind('\n\n', start, end)
            sentence_break = text.rfind('.', start, end)

            best_break = max(paragragh_break, sentence_break)

            if best_break > start + chunk_size // 2:
                end = best_break + 1
        
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)
        
        if end >= len(text):
            break
        
        start = max(end - chunk_overlap, start + 1)
    
    return chunks

def parse_markdown_sections(
    markdown_text: str
) -> tuple[str, list[tuple[str, str]]]:
    '''Extract the document title and divide the document by H2 headings.'''

    lines = markdown_text.splitlines()

    title = 'Untitled Document'
    sections = []
    current_heading = 'Overview'
    current_lines = []

    for line in lines:
        stripped_line = line.strip()

        # Extract the title of the document
        if stripped_line.startswith('# ') and title == 'Untitled Document':
            title = stripped_line[2:].strip()
            continue
        
        # Extract the sections of the document
        if stripped_line.startswith('##'):
            if current_lines:
                section_text = '\n'.join(current_lines).strip()
                if section_text:
                    sections.append((current_heading, section_text))

            current_heading = stripped_line[3:].strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        section_text = '\n'.join(current_lines).strip()
        if section_text:
            sections.append((current_heading, section_text))

    return title, sections

def chunk_markdown_file(
    file_path: Path,
    chunk_size: int = 800,
    chunk_overlap: int = 120
) -> list[DocumentChunk]:
    '''Chunk a markdown file into overlapping chunks.'''

    markdown_text = file_path.read_text(encoding='utf-8')
    title, sections = parse_markdown_sections(markdown_text)

    doc_id = file_path.stem
    chunks = []
    chunk_index = 0

    for heading, section_text in sections:
        section_chunks = split_text_with_overlap(section_text, chunk_size, chunk_overlap)

        for section_chunk in section_chunks:
            chunk_id = f'{doc_id}#{chunk_index:03d}'

            full_text = (
                f'Document: {title}\n'
                f'Section: {heading}\n\n'
                f'{section_chunk}'
            )

            chunks.append(DocumentChunk(
                chunk_id=chunk_id,
                doc_id=doc_id,
                title=title,
                heading=heading,
                text=full_text,
                source=file_path.name,
                chunk_index=chunk_index,
            ))

            chunk_index += 1
    
    return chunks

def load_and_chunk_directory(
    kb_dir: str | Path,
    chunk_size: int = 800,
    chunk_overlap: int = 120
) -> list[DocumentChunk]:
    '''Load and chunk all markdown files in a directory.'''

    kb_path = Path(kb_dir)

    if not kb_path.exists():
        raise FileNotFoundError(f"Knowledge base directory not found: {kb_path}")
    
    markdown_files = sorted(kb_path.glob('*.md'))

    if not markdown_files:
        raise FileNotFoundError(f"No markdown files found in {kb_path}")
    
    all_chunks = []

    for file_path in markdown_files:
        file_chunks = chunk_markdown_file(file_path, chunk_size, chunk_overlap)
        all_chunks.extend(file_chunks)
    
    return all_chunks
