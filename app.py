
# reading_gui_full40_lax.py
# pip install PySide6 pandas openpyxl
import sys, os, json, datetime
from typing import Dict, Any, List, Tuple
import pandas as pd
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFileDialog, QVBoxLayout,
    QPushButton, QTextEdit, QLabel, QHBoxLayout, QMessageBox
)
from PySide6.QtCore import Qt

ALLOWED_TYPES = {"MCQ1","MCQN","TFNG","YNNG","SHORT"}
ALLOWED_ROW_TYPES = {"PART","GROUP","Q","QUESTION"}
TFNG = {"T":"TRUE","F":"FALSE","NG":"NOT GIVEN","TRUE":"TRUE","FALSE":"FALSE","NOT GIVEN":"NOT GIVEN"}
YNNG = {"Y":"YES","N":"NO","NG":"NOT GIVEN","YES":"YES","NO":"NO","NOT GIVEN":"NOT GIVEN"}

COLS = [
    "RowType","PartNo","PartTitle","PartDescription","Header","ImageURL","Passage",
    "GroupTitle","GroupDescription","Pool","QNo","Prompt","Type","Options","Answers","Explanation"
]

def split(s: str, sep: str) -> List[str]:
    """Safe splitter that trims and ignores empties."""
    if s is None: return []
    return [x.strip() for x in str(s).split(sep) if str(x).strip()!=""]

def options_from(text: str) -> List[Dict[str,str]]:
    """Build labeled options A.. from a '|' separated string."""
    items = split(text, "|")
    return [{"label": chr(ord("A")+i), "text": t} for i, t in enumerate(items)] if items else []

def resolve_mcq_lax(ans_cell: str, options: List[Dict[str,str]], warnings: List[str], qno: Any) -> List[str]:
    """
    Normalize MCQ answers to letters (lax).
    - Accept letters or option texts
    - Unknown tokens are ignored (warning), but parsing continues
    - Dedupe while preserving order
    """
    if not ans_cell:
        return []
    labels = {o["label"]: o["text"] for o in options}
    by_text = {o["text"].strip().casefold(): o["label"] for o in options}
    out = []
    for a in split(ans_cell, ","):
        A = a.upper()
        if A in labels:
            out.append(A); continue
        lab = by_text.get(a.strip().casefold())
        if lab:
            out.append(lab)
        else:
            warnings.append(f"Q{qno}: unknown MCQ answer token '{a}' (ignored).")
    seen=set(); res=[]
    for x in out:
        if x not in seen:
            seen.add(x); res.append(x)
    return res

def validate_row_type_lax(rt: str, warnings: List[str], row_idx: int) -> str:
    """Map 'QUESTION' → 'Q' and validate RowType (lax: unknown rows are skipped)."""
    up = (rt or "").strip().upper()
    if up == "QUESTION": up = "Q"
    if up not in ALLOWED_ROW_TYPES:
        warnings.append(f"Row {row_idx}: invalid RowType '{rt}' (row skipped).")
        return ""  # signal skip
    return up

def validate_type_lax(t: str, has_options: bool, warnings: List[str], qno: Any) -> str:
    """
    Validate Question Type (lax).
    - If empty: infer MCQ1 if options exist, else SHORT
    - If invalid: fallback to inferred type and warn
    """
    inferred = "MCQ1" if has_options else "SHORT"
    up = (t or "").strip().upper()
    if not up:
        return inferred
    if up not in ALLOWED_TYPES:
        warnings.append(f"Q{qno}: invalid Type '{t}' (fallback to {inferred}).")
        return inferred
    return up

def parse_excel_lax(path: str) -> Tuple[Dict[str, Any], List[str]]:
    """
    LAX parser for a single-sheet 'Reading' Excel organized as PART → GROUP → Q.
    - Never raises on content errors; logs warnings and continues.
    - Best-effort JSON: skips unknown rows, auto-fills missing fields when sensible.
    """
    warnings: List[str] = []
    try:
        df = pd.read_excel(path, sheet_name="Reading", dtype=str).fillna("")
    except Exception as e:
        # Only hard error we surface: file I/O / sheet missing
        raise

    # Ensure all expected columns exist; add missing ones as empty
    missing_cols = [c for c in COLS if c not in df.columns]
    for c in missing_cols:
        df[c] = ""
        warnings.append(f"Missing column '{c}' added as empty.")

    parts: List[Dict[str, Any]] = []
    current_part: Dict[str, Any] = None
    current_group: Dict[str, Any] = None
    last_part_no = None
    last_qno = 0

    for idx, row in df.iterrows():
        row_num = idx + 2  # header is row 1
        rowtype = validate_row_type_lax(row["RowType"], warnings, row_num)
        if not rowtype:
            continue  # skip invalid row

        part_no_raw = (row["PartNo"] or "").strip()
        part_no = part_no_raw or last_part_no

        if rowtype == "PART":
            # Start new Part
            try:
                part_no_int = int(part_no) if part_no else len(parts)+1
            except:
                part_no_int = len(parts)+1
                warnings.append(f"Row {row_num}: PartNo '{part_no}' invalid → auto {part_no_int}.")
            current_part = {
                "part_no": part_no_int,
                "title": (row["PartTitle"] or "").strip(),
                "description": (row["PartDescription"] or "").strip(),
                "header": (row["Header"] or "").strip(),
                "image_url": (row["ImageURL"] or "").strip(),
                "passage": (row["Passage"] or "").strip(),
                "groups": []
            }
            parts.append(current_part)
            last_part_no = str(part_no_int)
            current_group = None
            continue

        if rowtype == "GROUP":
            # If GROUP before any PART, auto-create a Part
            if current_part is None:
                auto_no = len(parts)+1
                warnings.append(f"Row {row_num}: GROUP before PART → auto-create Part {auto_no}.")
                current_part = {
                    "part_no": auto_no,
                    "title": "",
                    "description": "",
                    "header": "",
                    "image_url": "",
                    "passage": "",
                    "groups": []
                }
                parts.append(current_part)
                last_part_no = str(auto_no)
            current_group = {
                "title": (row["GroupTitle"] or "").strip(),
                "description": (row["GroupDescription"] or "").strip(),
                "pool": options_from((row["Pool"] or "")),
                "questions": []
            }
            current_part["groups"].append(current_group)
            continue

        if rowtype == "Q":
            # If QUESTION before any GROUP, auto-create a Group
            if current_part is None:
                auto_no = len(parts)+1
                warnings.append(f"Row {row_num}: QUESTION before PART → auto-create Part {auto_no}.")
                current_part = {
                    "part_no": auto_no,
                    "title": "",
                    "description": "",
                    "header": "",
                    "image_url": "",
                    "passage": "",
                    "groups": []
                }
                parts.append(current_part)
                last_part_no = str(auto_no)
            if current_group is None:
                warnings.append(f"Row {row_num}: QUESTION before GROUP → auto-create Group in Part {current_part['part_no']}.")
                current_group = {"title":"", "description":"", "pool": [], "questions":[]}
                current_part["groups"].append(current_group)

            qno_raw = (row["QNo"] or "").strip()
            if qno_raw.isdigit():
                qno = int(qno_raw)
            else:
                qno = last_qno + 1 if last_qno else 1
                warnings.append(f"Row {row_num}: invalid QNo '{qno_raw}' → auto {qno}.")
            last_qno = qno

            opts_row = options_from((row["Options"] or ""))
            opts = opts_row or current_group["pool"]
            qtype = validate_type_lax(row["Type"], bool(opts), warnings, qno)

            ans_cell = (row["Answers"] or "").strip()

            if qtype in {"MCQ1","MCQN"}:
                if not opts:
                    warnings.append(f"Q{qno}: {qtype} missing Options/Pool (answers set empty).")
                    answers = []
                else:
                    answers = resolve_mcq_lax(ans_cell, opts, warnings, qno)
            elif qtype == "TFNG":
                key = TFNG.get(ans_cell.upper(),"") if ans_cell else ""
                if not key and ans_cell:
                    warnings.append(f"Q{qno}: invalid TFNG token '{ans_cell}' (answers empty).")
                answers = [key] if key else []
            elif qtype == "YNNG":
                key = YNNG.get(ans_cell.upper(),"") if ans_cell else ""
                if not key and ans_cell:
                    warnings.append(f"Q{qno}: invalid YNNG token '{ans_cell}' (answers empty).")
                answers = [key] if key else []
            else:  # SHORT
                answers = split(ans_cell, ",") if ans_cell else []

            q = {"no": qno, "type": qtype, "prompt": (row["Prompt"] or "").strip()}
            if opts: q["options"] = opts
            if answers: q["answers"] = answers
            expl = (row["Explanation"] or "").strip()
            if expl: q["explanation"] = expl
            current_group["questions"].append(q)
            continue

    data = {"parts": parts, "created_at": datetime.datetime.utcnow().replace(microsecond=0).isoformat()+"Z"}
    return data, warnings

class MainWindow(QMainWindow):
    """4-button GUI: Open Excel, Preview JSON, Download Template, Save JSON (lax parsing)."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IELTS Reading — Excel → JSON (Full 40, LAX)")
        self.resize(1000, 760)
        self._excel=None; self._json=None; self._warnings: List[str] = []

        self.path_label = QLabel("No Excel selected")
        self.path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.btn_open = QPushButton("Open Excel…")
        self.btn_preview = QPushButton("Preview JSON")
        self.btn_template = QPushButton("Download Template…")
        self.btn_save = QPushButton("Save JSON…")

        self.btn_open.clicked.connect(self.on_open)
        self.btn_preview.clicked.connect(self.on_preview)
        self.btn_template.clicked.connect(self.on_template)
        self.btn_save.clicked.connect(self.on_save)

        top = QHBoxLayout()
        top.addWidget(self.btn_open)
        top.addWidget(self.btn_preview)
        top.addWidget(self.btn_template)
        top.addWidget(self.btn_save)
        top.addStretch()

        self.log = QTextEdit(); self.log.setReadOnly(True)
        self.preview = QTextEdit(); self.preview.setReadOnly(True)
        self.preview.setLineWrapMode(QTextEdit.NoWrap)
        self.preview.setTabStopDistance(4 * self.preview.fontMetrics().horizontalAdvance(' '))

        layout = QVBoxLayout()
        layout.addWidget(self.path_label)
        layout.addLayout(top)
        layout.addWidget(QLabel("Log:"))
        layout.addWidget(self.log, 1)
        layout.addWidget(QLabel("JSON Preview:"))
        layout.addWidget(self.preview, 2)

        w = QWidget(); w.setLayout(layout)
        self.setCentralWidget(w)

    def log_info(self, s: str):
        self.log.append(s)

    def on_open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose Excel", "", "Excel (*.xlsx)")
        if not path: return
        self._excel=path; self.path_label.setText(path)
        self.log_info(f"Loaded: {os.path.basename(path)}")

    def on_preview(self):
        if not self._excel:
            QMessageBox.information(self, "Info", "Pick an Excel file first.")
            return
        try:
            data, warnings = parse_excel_lax(self._excel)
            self._json = data; self._warnings = warnings
            self.preview.setPlainText(json.dumps(data, ensure_ascii=False, indent=2))
            if warnings:
                self.log_info("Warnings:")
                for w in warnings:
                    self.log_info("• " + w)
            else:
                self.log_info("Parse ✓ OK (no warnings)")
        except Exception as e:
            # Only I/O-level errors should end up here
            self._json=None; self.preview.clear()
            self.log_info(f"Fatal parse error: {e}")
            QMessageBox.warning(self, "Parse error", str(e))

    def on_template(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Template", "./template/reading.xlsx", "Excel (*.xlsx)")
        if not path: return
        try:
            write_template(path)
            self.log_info(f"Template saved → {path}")
            QMessageBox.information(self, "Done", f"Template saved → {path}")
        except Exception as e:
            QMessageBox.critical(self, "Save error", str(e))

    def on_save(self):
        if not self._json:
            QMessageBox.information(self, "Info", "No JSON to save. Click Preview first.")
            return
        out, _ = QFileDialog.getSaveFileName(self, "Save JSON", "reading.json", "JSON (*.json)")
        if not out: return
        try:
            with open(out, "w", encoding="utf-8") as f:
                json.dump(self._json, f, ensure_ascii=False, indent=2)
            self.log_info(f"Saved JSON → {out}")
        except Exception as e:
            QMessageBox.critical(self, "Save error", str(e))

def write_template(path: str):
    """
    Generate the full 40-question Excel template on the fly (no external file),
    then attach Excel data validations:
      - RowType dropdown: PART/GROUP/Q
      - Type dropdown: MCQ1/MCQN/TFNG/YNNG/SHORT
      - QNo: whole number ≥ 1
    """
    import os
    import pandas as pd
    from openpyxl import load_workbook
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.utils import get_column_letter

    # Ensure parent directory exists (e.g., ./template)
    parent = os.path.dirname(path)
    if parent and not os.path.exists(parent):
        os.makedirs(parent, exist_ok=True)

    COLS = [
        "RowType","PartNo","PartTitle","PartDescription","Header","ImageURL","Passage",
        "GroupTitle","GroupDescription","Pool","QNo","Prompt","Type","Options","Answers","Explanation"
    ]

    rows = []

    # ---------- PART 1 ----------
    rows += [
        ["PART", 1, "Reading Passage 1",
         "You should spend about 20 minutes on Questions 1–13.",
         "Passage 1 Header", "", "Paste passage A–E here…",
         "", "", "", "", "", "", "", "", ""],
        ["GROUP", "", "", "", "", "", "",
         "Questions 1–4", "Which paragraph contains each of the following pieces of information?", "A|B|C|D|E",
         "", "", "", "", "", ""],
    ]
    for q in range(1,5):
        rows.append(["Q", "", "", "", "", "", "", "", "", "", q, f"Item {q}", "MCQ1", "", "", ""])

    rows += [
        ["GROUP", "", "", "", "", "", "",
         "Questions 5–8", "Complete the following sentences using NO MORE THAN THREE WORDS from the text for each gap.", "",
         "", "", "", "", "", ""],
    ]
    for q in range(5,9):
        rows.append(["Q", "", "", "", "", "", "", "", "", "", q, f"Sentence for Q{q}: _______.", "SHORT", "", "", ""])

    rows += [
        ["GROUP", "", "", "", "", "", "",
         "Questions 9–13", "Do the statements agree with the information given in Reading Passage 1? Write TRUE/FALSE/NOT GIVEN.", "",
         "", "", "", "", "", ""],
    ]
    for q in range(9,14):
        rows.append(["Q", "", "", "", "", "", "", "", "", "", q, f"Statement Q{q}.", "TFNG", "", "", ""])

    # ---------- PART 2 ----------
    rows += [
        ["PART", 2, "Reading Passage 2",
         "You should spend about 20 minutes on Questions 14–26.",
         "Passage 2 Header", "", "Paste passage A–G here…",
         "", "", "", "", "", "", "", "", ""],
        ["GROUP", "", "", "", "", "", "",
         "Questions 14–17", "Which paragraph does each heading best fit?", "A|B|C|D|E|F|G",
         "", "", "", "", "", ""],
    ]
    for q in range(14,18):
        rows.append(["Q", "", "", "", "", "", "", "", "", "", q, f"Heading Q{q}", "MCQ1", "", "", ""])

    rows += [
        ["GROUP", "", "", "", "", "", "",
         "Questions 18–22", "Choose FIVE statements which are TRUE. (Use pool A–H)",
         "A|B|C|D|E|F|G|H",
         "", "", "", "", "", ""],
    ]
    for q in range(18,23):
        rows.append(["Q", "", "", "", "", "", "", "", "", "", q, f"Pick TRUE statement Q{q}", "MCQ1", "", "", ""])

    rows += [
        ["GROUP", "", "", "", "", "", "",
         "Questions 23–26", "Choose the correct letter, A, B or C.", "",
         "", "", "", "", "", ""],
        ["Q", "", "", "", "", "", "", "", "", "", 23, "Question 23", "MCQ1", "Option A|Option B|Option C", "", ""],
        ["Q", "", "", "", "", "", "", "", "", "", 24, "Question 24", "MCQ1", "Option A|Option B|Option C", "", ""],
        ["Q", "", "", "", "", "", "", "", "", "", 25, "Question 25", "MCQ1", "Option A|Option B|Option C", "", ""],
        ["Q", "", "", "", "", "", "", "", "", "", 26, "Question 26", "MCQ1", "Option A|Option B|Option C", "", ""],
    ]

    # ---------- PART 3 ----------
    rows += [
        ["PART", 3, "Reading Passage 3",
         "You should spend about 20 minutes on Questions 27–40.",
         "Passage 3 Header", "", "Paste passage text here…",
         "", "", "", "", "", "", "", "", ""],
        ["GROUP", "", "", "", "", "", "",
         "Questions 27–30", "For each question, only ONE of the choices is correct.", "",
         "", "", "", "", "", ""],
    ]
    for q in range(27,31):
        rows.append(["Q", "", "", "", "", "", "", "", "", "", q, f"Question {q}", "MCQ1", "A1|B1|C1", "", ""])

    rows += [
        ["GROUP", "", "", "", "", "", "",
         "Questions 31–35", "Complete the sentences using NO MORE THAN THREE WORDS.", "",
         "", "", "", "", "", ""],
    ]
    for q in range(31,36):
        rows.append(["Q", "", "", "", "", "", "", "", "", "", q, f"Sentence Q{q}: _______.", "SHORT", "", "", ""])

    rows += [
        ["GROUP", "", "", "", "", "", "",
         "Questions 36–40", "Do the statements agree with the information in Reading Passage 3? Write TRUE/FALSE/NOT GIVEN.", "",
         "", "", "", "", "", ""],
    ]
    for q in range(36,41):
        rows.append(["Q", "", "", "", "", "", "", "", "", "", q, f"Statement Q{q}.", "TFNG", "", "", ""])

    df = pd.DataFrame(rows, columns=COLS)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Reading", index=False)

    # Attach data validations
    from openpyxl import load_workbook
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.utils import get_column_letter

    wb = load_workbook(path)
    ws = wb["Reading"]

    # RowType dropdown
    dv_row = DataValidation(type="list", formula1='"PART,GROUP,Q"', allow_blank=False, showErrorMessage=True)
    ws.add_data_validation(dv_row)
    row_col_idx = COLS.index("RowType")+1
    dv_row.add(f"{get_column_letter(row_col_idx)}2:{get_column_letter(row_col_idx)}1000")

    # Type dropdown
    dv_type = DataValidation(type="list", formula1='"MCQ1,MCQN,TFNG,YNNG,SHORT"', allow_blank=True, showErrorMessage=True)
    ws.add_data_validation(dv_type)
    type_col_idx = COLS.index("Type")+1
    dv_type.add(f"{get_column_letter(type_col_idx)}2:{get_column_letter(type_col_idx)}1000")

    # QNo ≥ 1
    dv_qno = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="1", allow_blank=True, showErrorMessage=True)
    ws.add_data_validation(dv_qno)
    qno_col_idx = COLS.index("QNo")+1
    dv_qno.add(f"{get_column_letter(qno_col_idx)}2:{get_column_letter(qno_col_idx)}1000")

    ws.freeze_panes = "A2"
    wb.save(path)

def main():
    app = QApplication(sys.argv)
    w = MainWindow(); w.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
