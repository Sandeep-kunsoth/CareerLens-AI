from collections.abc import Sequence

import pymupdf


def create_pdf(pages: Sequence[str], password: str | None = None) -> bytes:
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)

    if password is None:
        content = document.tobytes()
    else:
        content = document.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw="test-owner-password",
            user_pw=password,
        )
    document.close()
    return content
