from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .config import load_config, save_config
from .environment import check_runtime
from .pipeline import GenerationRequest, run as run_pipeline
from .themes import theme_label, theme_names
from .utils import open_folder


class PipelineWorker(QThread):
    log_signal = Signal(str)
    progress_signal = Signal(int)
    finished_signal = Signal(dict)
    failed_signal = Signal(str)

    def __init__(self, request: GenerationRequest, config: dict[str, Any]) -> None:
        super().__init__()
        self.request = request
        self.config = config

    def run(self) -> None:
        try:
            result = run_pipeline(
                self.request,
                self.config,
                log=self.log_signal.emit,
                progress=self.progress_signal.emit,
            )
            self.finished_signal.emit(result)
        except Exception as exc:
            self.failed_signal.emit(str(exc))


class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Portable PPT Studio")
        self.resize(900, 760)
        self.config = load_config()
        self.worker: PipelineWorker | None = None
        self.last_result: dict[str, Any] | None = None
        self._build_ui()
        self._load_config_into_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        title = QLabel("Portable PPT Studio")
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        root.addWidget(title)

        form = QFormLayout()
        self.project_input = QLineEdit("My Deck")
        form.addRow("项目名称", self.project_input)
        root.addLayout(form)

        input_group = QGroupBox("输入源：PDF / Word / Excel / 网页 / 纯文本")
        input_layout = QVBoxLayout(input_group)
        self.file_list = QListWidget()
        input_layout.addWidget(self.file_list)
        buttons = QHBoxLayout()
        add_file_btn = QPushButton("添加文件")
        add_url_btn = QPushButton("添加网址")
        remove_btn = QPushButton("移除选中")
        clear_btn = QPushButton("清空")
        add_file_btn.clicked.connect(self._add_files)
        add_url_btn.clicked.connect(self._add_url)
        remove_btn.clicked.connect(self._remove_selected)
        clear_btn.clicked.connect(self.file_list.clear)
        buttons.addWidget(add_file_btn)
        buttons.addWidget(add_url_btn)
        buttons.addWidget(remove_btn)
        buttons.addWidget(clear_btn)
        buttons.addStretch(1)
        input_layout.addLayout(buttons)
        self.direct_text = QPlainTextEdit()
        self.direct_text.setPlaceholderText("也可以直接粘贴文本内容...")
        self.direct_text.setMaximumHeight(120)
        input_layout.addWidget(self.direct_text)
        root.addWidget(input_group)

        option_group = QGroupBox("生成选项")
        option_layout = QFormLayout(option_group)
        self.format_combo = QComboBox()
        self.format_combo.addItem("HTML 网页版", "html")
        self.format_combo.addItem("PPTX 原生版", "pptx")
        self.theme_combo = QComboBox()
        for key in theme_names():
            self.theme_combo.addItem(theme_label(key), key)
        option_layout.addRow("输出格式", self.format_combo)
        option_layout.addRow("网页主题", self.theme_combo)

        checks = QHBoxLayout()
        self.native_charts_check = QCheckBox("原生图表")
        self.native_charts_check.setChecked(True)
        self.notes_check = QCheckBox("演讲者备注")
        self.notes_check.setChecked(True)
        self.narration_check = QCheckBox("生成旁白")
        self.preview_check = QCheckBox("Office/WPS 渲染预览")
        self.preview_check.setChecked(True)
        checks.addWidget(self.native_charts_check)
        checks.addWidget(self.notes_check)
        checks.addWidget(self.narration_check)
        checks.addWidget(self.preview_check)
        checks.addStretch(1)
        option_layout.addRow("能力选项", checks)

        self.llm_check = QCheckBox("启用 LLM 规划")
        option_layout.addRow("", self.llm_check)
        self.llm_base_input = QLineEdit()
        self.llm_key_input = QLineEdit()
        self.llm_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.llm_model_input = QLineEdit()
        option_layout.addRow("API Base URL", self.llm_base_input)
        option_layout.addRow("API Key", self.llm_key_input)
        option_layout.addRow("模型", self.llm_model_input)
        root.addWidget(option_group)

        action_row = QHBoxLayout()
        self.generate_btn = QPushButton("生成")
        self.generate_btn.clicked.connect(self._generate)
        self.env_btn = QPushButton("环境检测")
        self.env_btn.clicked.connect(self._show_environment)
        self.open_btn = QPushButton("打开输出目录")
        self.open_btn.clicked.connect(self._open_output)
        self.open_btn.setEnabled(False)
        action_row.addWidget(self.generate_btn)
        action_row.addWidget(self.env_btn)
        action_row.addWidget(self.open_btn)
        action_row.addStretch(1)
        root.addLayout(action_row)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        root.addWidget(self.progress)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(2000)
        root.addWidget(self.log_view, 1)

    def _load_config_into_ui(self) -> None:
        llm = self.config.get("llm", {})
        self.llm_check.setChecked(bool(llm.get("enabled")))
        self.llm_base_input.setText(str(llm.get("base_url", "")))
        self.llm_key_input.setText(str(llm.get("api_key", "")))
        self.llm_model_input.setText(str(llm.get("model", "")))

    def _collect_config(self) -> dict[str, Any]:
        config = self.config
        llm = config.get("llm", {})
        providers = list(llm.get("providers", []))
        if not providers:
            providers = [{"name": "primary", "base_url": "", "api_key": "", "model": ""}]
        providers[0]["name"] = "primary"
        providers[0]["base_url"] = self.llm_base_input.text().strip()
        providers[0]["api_key"] = self.llm_key_input.text().strip()
        providers[0]["model"] = self.llm_model_input.text().strip()
        providers[0]["timeout_seconds"] = 90
        config["llm"] = {
            "enabled": self.llm_check.isChecked(),
            "base_url": self.llm_base_input.text().strip(),
            "api_key": self.llm_key_input.text().strip(),
            "model": self.llm_model_input.text().strip(),
            "timeout_seconds": 90,
            "providers": providers,
        }
        save_config(config)
        return config

    def _add_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择输入文件",
            "",
            "Supported Files (*.pdf *.docx *.doc *.xlsx *.xlsm *.xls *.txt *.md *.html *.htm);;All Files (*)",
        )
        for path in paths:
            self.file_list.addItem(path)

    def _add_url(self) -> None:
        url, ok = QInputDialog.getText(self, "添加网址", "输入网页地址:")
        if ok and url.strip():
            self.file_list.addItem(url.strip())

    def _remove_selected(self) -> None:
        for item in self.file_list.selectedItems():
            self.file_list.takeItem(self.file_list.row(item))

    def _request(self) -> GenerationRequest:
        inputs = [self.file_list.item(i).text() for i in range(self.file_list.count())]
        return GenerationRequest(
            project_name=self.project_input.text().strip() or "My Deck",
            inputs=inputs,
            direct_text=self.direct_text.toPlainText(),
            output_format=str(self.format_combo.currentData()),
            theme=str(self.theme_combo.currentData()),
            use_llm=self.llm_check.isChecked(),
            native_charts=self.native_charts_check.isChecked(),
            include_notes=self.notes_check.isChecked(),
            generate_narration=self.narration_check.isChecked(),
            render_preview=self.preview_check.isChecked(),
        )

    def _generate(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        request = self._request()
        config = self._collect_config()
        self.log_view.clear()
        self.progress.setValue(0)
        self.generate_btn.setEnabled(False)
        self.env_btn.setEnabled(False)
        self.worker = PipelineWorker(request, config)
        self.worker.log_signal.connect(self._append_log)
        self.worker.progress_signal.connect(self.progress.setValue)
        self.worker.finished_signal.connect(self._on_finished)
        self.worker.failed_signal.connect(self._on_failed)
        self.worker.start()

    def _append_log(self, message: str) -> None:
        self.log_view.appendPlainText(message)

    def _on_finished(self, result: dict[str, Any]) -> None:
        self.last_result = result
        self.generate_btn.setEnabled(True)
        self.env_btn.setEnabled(True)
        self.open_btn.setEnabled(True)
        files = "\n".join(result.get("files", []))
        QMessageBox.information(
            self,
            "生成完成",
            f"共 {result.get('slides', 0)} 页。\n\n{files}",
        )
        if self.config.get("output", {}).get("open_after_generate", True):
            open_folder(Path(result["output_dir"]))

    def _on_failed(self, message: str) -> None:
        self.generate_btn.setEnabled(True)
        self.env_btn.setEnabled(True)
        self._append_log(f"ERROR: {message}")
        QMessageBox.critical(self, "生成失败", message)

    def _show_environment(self) -> None:
        info = check_runtime()
        lines = [
            f"Python: {info['python']}",
            f"PySide6: {'OK' if info['PySide6'] else 'MISSING'}",
            f"python-pptx: {'OK' if info['python-pptx'] else 'MISSING'}",
            f"PDF/DOCX/XLSX: {'OK' if info['pdfplumber'] and info['python-docx'] and info['openpyxl'] else 'PARTIAL'}",
            f"edge-tts: {'OK' if info['edge-tts'] else 'MISSING'}",
            f"Office PowerPoint: {'OK' if info['apps']['office'] else 'MISSING'}",
            f"WPS Presentation: {'OK' if info['apps']['wps'] else 'MISSING'}",
            f"Edge: {'OK' if info['apps']['edge'] else 'MISSING'}",
            f"Root: {info['root']}",
        ]
        QMessageBox.information(self, "环境检测", "\n".join(lines))

    def _open_output(self) -> None:
        if self.last_result:
            open_folder(Path(self.last_result["output_dir"]))
