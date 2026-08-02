import os
import sys
import subprocess
import csv
import traceback

import customtkinter as ctk
from tkinter import filedialog, messagebox

# 外観テーマの設定 (System, Dark, Light)
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


def open_file_with_associated_app(file_path):
    try:
        # OSごとにデフォルトの関連アプリで開く
        if sys.platform == "win32":
            os.startfile(file_path)
        elif sys.platform == "darwin":
            subprocess.run(["open", file_path])
        else:
            subprocess.run(["xdg-open", file_path])
        print(f"opened: {file_path}")
    except Exception as e:
        print(f"error: {e}")


def get_binary_path(binary_name):
    """PyInstallerの一時フォルダまたは現在のディレクトリからバイナリパスを取得"""
    if hasattr(sys, '_MEIPASS'):
        # PyInstallerで1ファイル化された際の一時展開先
        path = os.path.join(sys._MEIPASS, binary_name)
        if os.path.exists(path):
            return path

    # 通常実行時のカレントディレクトリ
    local_path = os.path.join(os.getcwd(), binary_name)
    if os.path.exists(local_path):
        return local_path

    # システム環境変数(PATH)にある場合
    return binary_name


class RgJqSearchApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # ウィンドウ基本設定
        self.title("ソースコード検索ツール")
        self.geometry("600x400")
        self.resizable(False, False)

        # 実行可能ファイルのパス解決 (PyInstallerでexe化した場合と通常実行の両対応)
        # self.rg_path = self.get_binary_path("rg.exe")
        self.rg_path = "/opt/homebrew/bin/rg"

        # --- UI コンポーネントの配置 ---

        # 1. 検索対象フォルダ選択
        self.folder_label = ctk.CTkLabel(self, text="検索対象フォルダ:", anchor="w")
        self.folder_label.pack(fill="x", padx=20, pady=(20, 5))

        self.folder_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.folder_frame.pack(fill="x", padx=20, pady=(0, 15))

        self.folder_entry = ctk.CTkEntry(self.folder_frame, placeholder_text="フォルダを選択してください")
        self.folder_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.browse_button = ctk.CTkButton(self.folder_frame, text="参照...", width=80, command=self.browse_folder)
        self.browse_button.pack(side="right")

        # 2. 検索対象
        self.keyword_label = ctk.CTkLabel(self, text="検索対象:", anchor="w")
        self.keyword_label.pack(fill="x", padx=20, pady=(0, 5))

        self.pattern_entry = ctk.CTkEntry(self, placeholder_text="globで指定(*.js)")
        self.pattern_entry.pack(fill="x", padx=20, pady=(0, 15))

        # 2. 検索キーワード
        self.keyword_label = ctk.CTkLabel(self, text="検索キーワード:", anchor="w")
        self.keyword_label.pack(fill="x", padx=20, pady=(0, 5))

        # 約4行分が見える高さ (height=80) に設定。超えた分は自動スクロールします
        self.keyword_textbox = ctk.CTkTextbox(self, height=80)
        self.keyword_textbox.pack(fill="x", padx=20, pady=(0, 15))

        # オプション設定 (全横並び配置)
        self.option_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.option_frame.pack(fill="x", padx=20, pady=(0, 15))

        # 1. 正規表現
        self.regex_var = ctk.BooleanVar(value=False)
        self.regex_checkbox = ctk.CTkCheckBox(self.option_frame, text="正規表現", variable=self.regex_var, checkbox_width=20, checkbox_height=20)
        self.regex_checkbox.pack(side="left", padx=(0, 15))

        # 2. 大文字・小文字区別
        self.strict_case = ctk.BooleanVar(value=False)
        self.strict_case_checkbox = ctk.CTkCheckBox(self.option_frame, text="大文字・小文字区別", variable=self.strict_case, checkbox_width=20, checkbox_height=20)
        self.strict_case_checkbox.pack(side="left", padx=(0, 15))

        # 3. サブフォルダ
        self.recursive = ctk.BooleanVar(value=True)
        self.recursive_checkbox = ctk.CTkCheckBox(self.option_frame, text="サブフォルダ", variable=self.recursive, checkbox_width=20, checkbox_height=20)
        self.recursive_checkbox.pack(side="left", padx=(0, 15))

        # 4. js関数
        self.js_func = ctk.BooleanVar(value=False)
        self.js_func_checkbox = ctk.CTkCheckBox(self.option_frame, text="関数情報付与(js)", variable=self.js_func, checkbox_width=20, checkbox_height=20)
        self.js_func_checkbox.pack(side="left")

        # 4. 検索実行ボタン
        self.search_button = ctk.CTkButton(
            self,
            text="検索を実行してCSV出力",
            height=40,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.run_search
        )
        self.search_button.pack(fill="x", padx=20, pady=(0, 15))

        # 状態表示ステータスバー
        self.status_label = ctk.CTkLabel(self, text="準備完了", anchor="w", text_color="gray")

        # 保存先リンク
        self.save_csv_link = ctk.CTkLabel(self, text="", anchor="w", text_color="#1f538d", cursor="hand2")


    def browse_folder(self):
        """フォルダ選択ダイアログを表示"""
        selected_dir = filedialog.askdirectory()
        if selected_dir:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, selected_dir)

        self.toggle_show_search_button(True)
        self.toggle_result(False)


    def toggle_show_search_button(self, is_show):
        if is_show:
            if not self.search_button.winfo_ismapped():
                self.search_button.pack(fill="x", padx=20, pady=(0, 15))
        else:
            if self.search_button.winfo_ismapped():
                self.search_button.pack_forget()


    def toggle_result(self, is_show):
        if is_show:
            if not self.status_label.winfo_ismapped():
                self.status_label.pack(fill="x", padx=20, pady=(0, 5))
                self.save_csv_link.pack(fill="x", padx=20, pady=(0, 10))
        else:
            if self.status_label.winfo_ismapped():
                self.status_label.pack_forget()
                self.save_csv_link.pack_forget()


    def run_search(self):
        target_dir = self.folder_entry.get().strip()
        # テキストボックスから全テキストを取得し、空行を除外してリスト化
        raw_keywords = self.keyword_textbox.get("1.0", "end").splitlines()
        keywords = [k.strip() for k in raw_keywords if k.strip()]

        is_regex = self.regex_var.get()
        is_strict_case = self.strict_case.get()
        is_recursive = self.recursive.get()
        is_js_func = self.js_func.get()

        # 入力チェック
        if not target_dir or not os.path.isdir(target_dir):
            messagebox.showerror("エラー", "有効な検索対象フォルダを選択してください。")
            return
        if not keywords:
            messagebox.showerror("エラー", "検索キーワードを入力してください。")
            return

        # 保存先CSVファイルの選択
        save_csv_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            title="検索結果の保存先を選択"
        )
        if not save_csv_path:
            return  # キャンセル時

        self.toggle_show_search_button(False)
        self.toggle_result(True)
        self.status_label.configure(text="検索を実行中...", text_color="orange")
        self.update_idletasks()

        try:
            # ripgrep コマンドの構築
            # -n: 行番号出力
            # --file=-: 標準出力から検索キーワードを指定
            # --json: 詳細情報出力
            rel_path = os.path.relpath(save_csv_path, target_dir).replace("\\", "/")
            ignore_glob = f"!/{rel_path}"
            target_glob = self.pattern_entry.get()
            cmd = [
                self.rg_path,
                "-n",
                "--file=-",
                "--json",
                f"--glob={ignore_glob}"
            ]
            if target_glob:
                cmd.append(f"--glob={target_glob}",)
            if not is_regex:
                cmd.append("-F")  # 固定文字列検索 (Fixed strings)
            if not is_strict_case:
                cmd.append("-i")  # 大文字・小文字区別なし (--ignore-case)
            if not is_recursive:
                cmd.append("--max-depth=1")  # カレントディレクトリのみ

            cmd.append("class")
            cmd.append(target_dir)

            # キーワード群を改行で結合して1つの文字列にする
            keywords_stdin = "\n".join(keywords)

            # rg コマンドの実行
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="ignore"
            )
            # communicate の引数に入力文字列を渡すことで、-f と同様に処理される
            stdout, stderr = process.communicate(input=keywords_stdin)

            # JSON lines形式の出力結果を解析してCSV化
            results = []
            import json

            for line in stdout.splitlines():
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    # ripgrepのJSON出力からマッチ行(match)を抽出
                    if data.get("type") == "match":
                        match_data = data["data"]
                        file_path = match_data["path"]["text"]
                        line_number = match_data["line_number"]
                        lines_text = match_data["lines"]["text"].strip()
                        keyword = match_data["submatches"][0]["match"]["text"]

                        results.append([keyword, file_path, line_number, lines_text])
                except json.JSONDecodeError:
                    continue

            # CSVへ書き出し (Excelで開いた際の文字化け防止のため utf-8-sig を指定)
            with open(save_csv_path, mode="w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["一致キーワード", "ファイルパス", "行番号", "一致テキスト"])  # ヘッダー
                writer.writerows(results)

            self.status_label.configure(text=f"完了: {len(results)} 件のマッチ結果を書き出しました。", text_color="green")
            # クリックイベントのバインド
            self.save_csv_link.configure(text=f"保存先: {save_csv_path}")
            self.save_csv_link.bind("<Button-1>", lambda _: open_file_with_associated_app(save_csv_path))
            if messagebox.askyesno('完了', '検索が完了しました。\nCSVファイルを開きますか？'):
                open_file_with_associated_app(save_csv_path)

        except FileNotFoundError:
            self.status_label.configure(text="エラー: rg.exe が見つかりません。", text_color="red")
            messagebox.showerror("エラー", "ripgrep (rg.exe) が見つかりませんでした。\n同一フォルダに rg.exe を配置してください。")
        except Exception as e:
            self.status_label.configure(text="エラーが発生しました。", text_color="red")
            messagebox.showerror("エラー", f"処理中にエラーが発生しました:\n{str(e)}")
            print(f"処理中にエラーが発生しました:\n{str(e)}")
            traceback.print_exc()


if __name__ == "__main__":
    app = RgJqSearchApp()
    app.mainloop()