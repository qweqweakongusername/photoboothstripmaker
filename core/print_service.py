import os
import sys
from typing import List, Dict, Optional, Tuple

HAS_WIN32 = False
try:
    import win32print
    import win32ui
    from PIL import Image, ImageWin
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False

class PrintService:
    @staticmethod
    def get_printers() -> List[Dict[str, str]]:
        """
        Returns a list of dictionaries with info for all available Windows printers.
        Each dict has: {'name': str, 'is_default': bool, 'status': str}
        """
        if not HAS_WIN32 or sys.platform != "win32":
            return [{"name": "Default Virtual Printer (Preview Only)", "is_default": True, "status": "Ready"}]

        try:
            default_printer = win32print.GetDefaultPrinter()
        except Exception:
            default_printer = ""

        printers_list = []
        try:
            # Enumerate local and connected network printers
            enum_flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
            raw_printers = win32print.EnumPrinters(enum_flags)

            for p in raw_printers:
                printer_name = p[2]
                is_def = (printer_name == default_printer)
                printers_list.append({
                    "name": printer_name,
                    "is_default": is_def,
                    "status": "Ready"
                })
        except Exception as e:
            print(f"[PrintService] Error enumerating printers: {e}")

        # Ensure at least default printer is in list if enumeration was empty
        if not printers_list and default_printer:
            printers_list.append({"name": default_printer, "is_default": True, "status": "Ready"})

        return printers_list

    @staticmethod
    def print_file(image_path: str, printer_name: Optional[str] = None, copies: int = 1) -> Tuple[bool, str]:
        """
        Spools an image file to the designated Windows printer.
        Returns (success: bool, message: str).
        """
        if not os.path.exists(image_path):
            return False, f"Print file not found: {image_path}"

        if not HAS_WIN32 or sys.platform != "win32":
            return False, "Windows printing is only supported on Windows with pywin32 installed."

        try:
            target_printer = printer_name or win32print.GetDefaultPrinter()
            if not target_printer:
                return False, "No default printer detected."

            img = Image.open(image_path)
            dib = ImageWin.Dib(img)

            for copy_idx in range(copies):
                hdc = win32ui.CreateDC()
                hdc.CreatePrinterDC(target_printer)
                hdc.StartDoc(f"Photobooth_A4_PrintJob_Copy_{copy_idx + 1}")
                hdc.StartPage()

                # Get printable width and height of the printer page
                printable_width = hdc.GetDeviceCaps(110)   # HORZRES
                printable_height = hdc.GetDeviceCaps(111)  # VERTRES

                dib.draw(hdc.GetHandle(), (0, 0, printable_width, printable_height))

                hdc.EndPage()
                hdc.EndDoc()
                hdc.DeleteDC()

            return True, f"Successfully spooled {copies} {'copy' if copies == 1 else 'copies'} to {target_printer}."

        except Exception as e:
            return False, f"Printer spooling error: {str(e)}"
