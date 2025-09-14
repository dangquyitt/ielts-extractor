# IELTS Reading Extractor

A tool to extract IELTS reading questions from Excel to JSON format.

## 1. Set Up Development Environment

```bash
# Create Python virtual environment
make venv

# Activate the virtual environment
source .venv/bin/activate  # On macOS/Linux
# Or on Windows:
# .venv\Scripts\activate

# Install dependencies
make install
```

## 2. Run the Application (Development Mode)

```bash
make run
# Or directly:
# .venv/bin/python app.py
```

## 3. Package the Application as Standalone Executable (No Python Required)

### Install PyInstaller (already done with `make install`)

### Package for Different Operating Systems

#### macOS
```bash
make build-mac
```
- The executable will be located in `dist/IELTS Extractor`

#### Windows
```bash
make build-win
```
- The executable will be located in `dist/IELTS Extractor.exe`

#### Linux
```bash
make build-linux
```
- The executable will be located in `dist/ielts-extractor`

### Notes
- To add a custom icon, use the parameter `--icon=icon.ico` (Windows) or `--icon=icon.icns` (macOS) in the Makefile.
- For Windows packaging, it's best to run the packaging process on a Windows machine (or use advanced cross-compilation).
- When running the packaged executable, no Python or additional libraries need to be installed.

## 4. Clean Build Files

```bash
make clean
```

---

For more detailed packaging instructions or help with creating icons, please ask!
