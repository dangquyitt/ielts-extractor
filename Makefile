
.PHONY: venv install build-mac build-win build-linux build-all clean

# Create Python virtual environment
venv:
	python3 -m venv .venv
	@echo "Virtual environment created. Activate with: source .venv/bin/activate"

# Install required Python libraries (run after activating venv)
install:
	.venv/bin/pip install -r requirements.txt
	.venv/bin/pip install pyinstaller

# Package for macOS (run after activating venv)
build-mac:
	.venv/bin/pyinstaller --name="IELTS Extractor" --windowed --onefile app.py

# Package for Windows (should be run on Windows)
build-win:
	.venv/bin/pyinstaller --name="IELTS Extractor" --windowed --onefile app.py

# Package for Linux
build-linux:
	.venv/bin/pyinstaller --name="ielts-extractor" --windowed --onefile app.py

# Build for all platforms (run on respective OS)
build-all: build-mac build-win build-linux

# Clean previous build files
clean:
	rm -rf build dist *.spec __pycache__
	
# Run the application in development mode
run:
	.venv/bin/python app.py
	