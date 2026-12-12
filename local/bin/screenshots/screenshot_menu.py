#!/usr/bin/env python3

import subprocess
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image

HOME = Path.home()
DESKTOP = HOME / "Desktop"
STORAGE_DIR = DESKTOP / "Pictures" / "Screenshots"
PDF_STORAGE_DIR = DESKTOP / "Pictures" / "PDF Screenshots"
CACHE_DIR = HOME / ".cache" / "screenshot_tool"
OUTPUT_PDF = DESKTOP / "Documents" / "ocr_output.pdf"
FUZZ_CONF = HOME / ".config" / "fuzzel" / "waybar.ini"


class ScreenshotManager:
    def __init__(
        self,
        storage_dir: Path,
        cache_dir: Path,
        pdf_storage_dir: Path,
        output_pdf: Path,
    ) -> None:
        self.storage_dir = storage_dir
        self.cache_dir = cache_dir
        self.pdf_storage_dir = pdf_storage_dir
        self.output_pdf = output_pdf
        # Ensure directories exist
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        # Sub-paths
        self.region_file = self.cache_dir / "region.txt"
        self.ocr_cache_png = self.cache_dir / "ocr_region.png"

    def _notify(self, msg: str, error: bool = False) -> None:
        title = "Screenshot Tool"
        if error:
            title = "Screenshot Error"
        subprocess.run(["notify-send", title, msg], check=False)

    def get_region(self) -> str:
        try:
            return (
                subprocess.check_output(["slurp"], stderr=subprocess.DEVNULL)
                .decode()
                .strip()
            )
        except (subprocess.CalledProcessError, FileNotFoundError):
            return ""

    def capture(self, region: str) -> Path | None:
        cmd = ["grim"]
        if region:
            cmd.extend(["-g", region])
        file_path = (
            self.storage_dir
            / f"screenshot_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.png"
        )
        cmd.append(str(file_path))
        try:
            subprocess.run(
                cmd,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return file_path
        except (subprocess.CalledProcessError, FileNotFoundError):
            self._notify("Capture failed.", error=True)
            return

    def open_storage_folder(self) -> None:
        try:
            subprocess.run(["xdg-open", str(self.storage_dir)], check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            self._notify("Could not open file manager.", error=True)

    def handle_capture(self, is_region: bool, edit: bool) -> None:
        region = self.get_region() if is_region else ""
        if is_region and not region:
            return
        img_path = self.capture(region)
        if img_path is None or not img_path.exists():
            return
        if edit:
            try:
                subprocess.run(
                    ["satty", "-f", str(img_path)],
                    check=True,
                )
            except FileNotFoundError:
                self._notify("Satty not found.", error=True)
        else:
            try:
                with img_path.open("rb") as f:
                    subprocess.run(["wl-copy"], input=f.read(), check=True)
                self._notify("Screenshot copied to clipboard.")
            except (subprocess.CalledProcessError, FileNotFoundError):
                self._notify("Failed to copy image to clipboard.", error=True)

    def extract_text_to_clipboard(self) -> None:
        try:
            subprocess.run(
                ["grim", "-g", self.get_region(), str(self.ocr_cache_png)],
                check=True,
            )
            if text := subprocess.run(
                ["tesseract", str(self.ocr_cache_png), "stdout", "-l", "eng"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip():
                subprocess.run(["wl-copy"], input=text, text=True, check=True)
                self._notify("Extracted text copied to clipboard!")
            else:
                self._notify("OCR complete, but no text found.", error=True)
        except (FileNotFoundError, subprocess.CalledProcessError):
            self._notify("OCR engine failed.", error=True)
        finally:
            self.ocr_cache_png.unlink(missing_ok=True)

    def select_persistent_region(self) -> None:
        if region := self.get_region():
            self.region_file.write_text(region, encoding="utf-8")
            self._notify(f"Target region anchored: {region}")

    def _load_persistent_region(self) -> str:
        if not self.region_file.exists():
            self._notify("Region not found. Select region first.", error=True)
            raise RuntimeError()
        return self.region_file.read_text(encoding="utf-8").strip()

    def _next_index(self) -> int:
        pngs = sorted(self.pdf_storage_dir.glob("[0-9]*.png"))
        if not pngs:
            return 0
        last_png_num = int(pngs[-1].stem)
        return last_png_num + 1

    def capture_persistent_region(self) -> None:
        region = self._load_persistent_region()
        self.pdf_storage_dir.mkdir(parents=True, exist_ok=True)
        screen_path = self.pdf_storage_dir / f"{self._next_index():03d}.png"
        try:
            subprocess.run(["grim", "-g", region, str(screen_path)], check=True)
            self._notify(f"Snippet saved to compilation queue: {screen_path.name}")
        except subprocess.CalledProcessError:
            self._notify("Failed capturing frozen region snapshot.", error=True)

    def compile_pdf(self) -> None:
        screenshots = sorted(self.pdf_storage_dir.glob("*.png"))
        if not screenshots:
            self._notify("No images found for PDF.", error=True)
            return
        tmp_pdf = self.cache_dir / "tmp.pdf"
        try:
            # Flatten Alpha channels in-place to avoid disk duplication or mogrify subprocesses
            for img_path in screenshots:
                with Image.open(img_path) as img:
                    has_alpha = img.mode in ("RGBA", "LA")  # LA=greyscale
                    has_transparency = img.mode == "P" and "transparency" in img.info
                    if has_alpha or has_transparency:
                        # Create a solid white background & paste image onto it to drop alpha
                        background = Image.new("RGB", img.size, (255, 255, 255))
                        if img.mode == "RGBA":
                            mask = img.split()[-1]
                        background.paste(img, mask=mask)
                        background.save(img_path, "PNG")
            # Compile straightened images to standard structural PDF container
            subprocess.run(
                ["img2pdf", *map(str, screenshots), "-o", str(tmp_pdf)],
                check=True,
            )
            self.output_pdf.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [
                    "ocrmypdf",
                    "--language",
                    "eng",
                    "--output-type",
                    "pdf",
                    "--jpeg-quality",
                    "100",
                    str(tmp_pdf),
                    str(self.output_pdf),
                ],
                check=True,
            )
            self._notify(f"OCR Pdf generated: {self.output_pdf.name}")
            for img in screenshots:
                img.unlink()
        except (FileNotFoundError, subprocess.CalledProcessError):
            self._notify("PDF conversion failed.", error=True)
        finally:
            tmp_pdf.unlink(missing_ok=True)


class ScreenshotApp:
    def __init__(self, manager: ScreenshotManager, config_path: Path) -> None:
        self.manager = manager
        self.config_path = config_path
        self.menu_layout = [
            "Full Screen → Copy",
            "Full Screen → Edit",
            "Region → Copy",
            "Region → Edit",
            "",
            "Region Text → Clipboard",
            "",
            "Region -> Cache File",
            "Cached Zone -> Screenshot",
            "Screenshots -> PDF",
            "Open Screenshots Folder",
            "",
            "Cancel",
        ]

    def execute_choice(self, choice: str) -> None:
        if choice == "Full Screen → Copy":
            self.manager.handle_capture(is_region=False, edit=False)
        elif choice == "Full Screen → Edit":
            self.manager.handle_capture(is_region=False, edit=True)
        elif choice == "Region → Copy":
            self.manager.handle_capture(is_region=True, edit=False)
        elif choice == "Region → Edit":
            self.manager.handle_capture(is_region=True, edit=True)
        elif choice == "Region Text → Clipboard":
            self.manager.extract_text_to_clipboard()
        elif choice == "Region -> Cache File":
            self.manager.select_persistent_region()
        elif choice == "Cached Zone -> Screenshot":
            self.manager.capture_persistent_region()
        elif choice == "Screenshots -> PDF":
            self.manager.compile_pdf()
        elif choice == "Open Screenshots Folder":
            self.manager.open_storage_folder()

    def run(self) -> None:
        lines = len(self.menu_layout)
        width = max(len(x) for x in self.menu_layout)
        conf = self.config_path
        if choice := subprocess.run(
            [
                "fuzzel",
                "--dmenu",
                f"--lines={lines}",
                f"--width={width}",
                f"--config={conf}",
            ],
            input="\n".join(self.menu_layout).encode(),
            stdout=subprocess.PIPE,
            check=True,
        ).stdout.decode():
            self.execute_choice(choice.strip())


def main() -> None:
    manager = ScreenshotManager(STORAGE_DIR, CACHE_DIR, PDF_STORAGE_DIR, OUTPUT_PDF)
    worker_actions = {
        "region": manager.select_persistent_region,
        "capture": manager.capture_persistent_region,
        "ocr": manager.compile_pdf,
    }
    if len(sys.argv) >= 2 and sys.argv[1] in worker_actions:
        worker_actions[sys.argv[1]]()
        sys.exit(0)
    ScreenshotApp(manager, FUZZ_CONF).run()


if __name__ == "__main__":
    main()
