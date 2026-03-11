# Project Guidelines: Pictures Scanner

## Project Overview
This application is designed to connect to home scanners and automate the process of digitizing physical photographs.
It enables users to scan a picture from the scanner's glass, perform cropping, and upload the final image directly to Google Drive.

### Key Features
- **Scanner Discovery:** Automatically scans the local network for available printers and scanners.
- **Proprietary Integration:** After identifying a scanner and its manufacturer, the application connects using the scanner's proprietary API.
- **Image Processing:** Supports scanning physical pictures (e.g., from old analogue cameras), cropping them to the desired size.
- **Cloud Integration:** Securely uploads the processed images to Google Drive.
- **User Interface:** A Python-based UI to control and monitor the entire scanning and uploading workflow.

## Development Guidelines

### Technology Stack
- **Language:** Use the latest version of Python.
- **Package Management:** Use `uv` for dependency management and environment handling.
- **UI Framework:** Ensure the UI is modern, intuitive, and "nice-looking".

### Architecture and Code Quality
- **Python Zen:** Adhere to the principles of "The Zen of Python" (PEP 20) in all aspects of development.
- **Type Hinting:** Use standard collection types (e.g., `list`, `dict`, `tuple`) for type hints instead of deprecated classes from the `typing` module (e.g., use `list[int]` instead of `List[int]`).
- **Data Structures:** Avoid overly complex nested data structures (e.g., dictionaries containing lists of dictionaries). Instead, encapsulate complex data in appropriate `@dataclass` structures to ensure clarity and type safety.
- **Clean Code:** Follow the best Python coding practices (PEP 8, clear naming conventions, etc.).
- **Maintainability:** Keep the codebase clean and modular.
- **Testability:** Write testable code and include unit/integration tests where appropriate.
- **Project Structure:**
    - Separate source files (`src/`).
    - Separate test files (`tests/`).
    - Separate resource files (`resources/` or `assets/`).

### Directives
- Always prioritize code readability and long-term maintainability.
- Ensure that the connection logic for proprietary APIs is well-encapsulated.
- Validate network discovery and scanner verification steps robustly.
