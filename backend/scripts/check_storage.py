"""Upload a tiny PDF to Supabase Storage, confirm it, delete it, confirm it is gone.

Run from the backend folder:
    python -m scripts.check_storage
"""
import sys
import uuid

import pymupdf

from app.services.storage import StorageError, build_storage_path, delete_file, file_exists, upload_pdf


def fail(error: Exception) -> None:
    print("   FAILED:", error, "| cause:", repr(getattr(error, "__cause__", None)))
    sys.exit(1)


def main() -> None:
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "SAMJHLY storage check")
    data = document.tobytes()
    document.close()

    path = build_storage_path(str(uuid.uuid4()), uuid.uuid4())

    try:
        print("1) Upload a test PDF")
        upload_pdf(path, data)
        print("   OK")

        print("2) File exists in storage")
        if not file_exists(path):
            print("   FAILED: file not found after upload")
            sys.exit(1)
        print("   OK")

        print("3) Delete the file")
        delete_file(path)
        print("   OK")

        print("4) File is gone")
        if file_exists(path):
            print("   FAILED: file still exists after delete")
            sys.exit(1)
        print("   OK")
    except StorageError as error:
        fail(error)

    print()
    print("Storage works. Ready for Batch 2D.")


if __name__ == "__main__":
    main()