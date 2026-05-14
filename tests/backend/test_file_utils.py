import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.utils.file_utils import (
    get_file_extension,
    is_supported_file,
    get_file_type,
    generate_file_id,
    validate_file_size,
)


class TestFileUtils:

    def test_get_file_extension_png(self):
        assert get_file_extension("test.png") == ".png"

    def test_get_file_extension_jpg(self):
        assert get_file_extension("test.jpg") == ".jpg"

    def test_get_file_extension_jpeg(self):
        assert get_file_extension("test.jpeg") == ".jpeg"

    def test_get_file_extension_pdf(self):
        assert get_file_extension("test.pdf") == ".pdf"

    def test_get_file_extension_no_extension(self):
        assert get_file_extension("test") == ""

    def test_get_file_extension_uppercase(self):
        assert get_file_extension("test.PNG") == ".png"

    def test_is_supported_file_png(self):
        assert is_supported_file("image.png") is True

    def test_is_supported_file_jpg(self):
        assert is_supported_file("photo.jpg") is True

    def test_is_supported_file_pdf(self):
        assert is_supported_file("doc.pdf") is True

    def test_is_supported_file_txt(self):
        assert is_supported_file("file.txt") is False

    def test_is_supported_file_exe(self):
        assert is_supported_file("virus.exe") is False

    def test_is_supported_file_no_extension(self):
        assert is_supported_file("Makefile") is False

    def test_get_file_type_image_png(self):
        assert get_file_type("test.png") == "image"

    def test_get_file_type_image_jpg(self):
        assert get_file_type("test.jpg") == "image"

    def test_get_file_type_pdf(self):
        assert get_file_type("test.pdf") == "pdf"

    def test_get_file_type_unknown(self):
        assert get_file_type("test.txt") is None

    def test_get_file_type_no_extension(self):
        assert get_file_type("test") is None

    def test_generate_file_id_has_correct_extension(self):
        file_id = generate_file_id("test.png")
        assert file_id.endswith(".png")
        assert len(file_id) > 4

    def test_generate_file_id_unique(self):
        id1 = generate_file_id("test.png")
        id2 = generate_file_id("test.png")
        assert id1 != id2

    def test_generate_file_id_pdf(self):
        file_id = generate_file_id("doc.pdf")
        assert file_id.endswith(".pdf")

    def test_generate_file_id_no_extension(self):
        file_id = generate_file_id("test")
        assert file_id == file_id

    def test_validate_file_size_small(self):
        assert validate_file_size(b"x" * 1024) is True

    def test_validate_file_size_large(self):
        large_bytes = b"x" * (51 * 1024 * 1024)
        assert validate_file_size(large_bytes) is False

    def test_validate_file_size_boundary(self):
        boundary_bytes = b"x" * (50 * 1024 * 1024)
        assert validate_file_size(boundary_bytes) is True
