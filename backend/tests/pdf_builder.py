"""Minimal PDF writer for tests: places text runs at absolute positions.

Keeps parser tests independent of real reports (which carry producers' names).
"""

from __future__ import annotations

PAGE_WIDTH = 595
PAGE_HEIGHT = 842

TextRun = tuple[float, float, str]  # (x, top, text) — top measured from the page top


def _escape(text: str) -> bytes:
    raw = text.encode("cp1252")
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def build_pdf(pages: list[list[TextRun]], font_size: float = 9) -> bytes:
    objects: list[bytes] = []

    def add(obj: bytes) -> int:
        objects.append(obj)
        return len(objects)

    font_id = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    pages_id = add(b"")  # placeholder, filled once page ids are known
    page_ids: list[int] = []
    for runs in pages:
        stream = b"".join(
            b"BT /F1 %s Tf 1 0 0 1 %.2f %.2f Tm (%s) Tj ET\n"
            % (str(font_size).encode(), x, PAGE_HEIGHT - top - font_size, _escape(text))
            for x, top, text in runs
        )
        content_id = add(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
        page_ids.append(
            add(
                b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %d %d] "
                b"/Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>"
                % (pages_id, PAGE_WIDTH, PAGE_HEIGHT, font_id, content_id)
            )
        )
    kids = b" ".join(b"%d 0 R" % page_id for page_id in page_ids)
    objects[pages_id - 1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, len(page_ids))
    catalog_id = add(b"<< /Type /Catalog /Pages %d 0 R >>" % pages_id)

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (index, obj)
    xref_at = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    out += b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        catalog_id,
        xref_at,
    )
    return bytes(out)


# Column positions copied from the real "Relatório de Descarga" layout.
HEADER_X = {"Produtor": 98, "Produto": 264, "Embalagem": 396, "Quantidade": 512}


def descarga_page(
    tables: list[tuple[str, list[tuple[str, str, str, str]]]],
    *,
    placa: str = "ABC1D23",
    motorista: str = "MOTORISTA TESTE",
    data_carga: str = "01/12/2026",
    total: str | None = None,
) -> list[TextRun]:
    """Builds one report page. Each table is (firma, [(produtor, produto, embalagem, qtd)])."""
    runs: list[TextRun] = [
        (22, 20, "TransBernal"),
        (203, 37, "Relatório de Descarga"),
        (161, 60, f"Data de da Formação de Carga: {data_carga}"),
        (22, 82, f"Placa: {placa}"),
        (300, 82, f"Motorista: {motorista}"),
    ]
    top = 110.0
    for firma, rows in tables:
        runs.append((22, top, f"Empresa:{firma}"))
        top += 19
        runs.extend((x, top, label) for label, x in HEADER_X.items())
        subtotal = 0
        for produtor, produto, embalagem, quantidade in rows:
            top += 16.5
            runs.extend(
                [
                    (85, top, produtor),
                    (262, top, produto),
                    (406, top, embalagem),
                    (560, top, quantidade),
                ]
            )
            subtotal += int(quantidade.replace(".", ""))
        top += 18.5
        runs.extend([(463, top, "SubTotal:"), (560, top, str(subtotal))])
        top += 17
    if total is not None:
        runs.extend([(490, top, "Total:"), (560, top, total)])
    runs.append((520, 800, "Pagina 1"))
    return runs
