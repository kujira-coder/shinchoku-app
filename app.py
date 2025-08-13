import streamlit as st
import datetime
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import os
import json # ### JSONを扱うためにインポート

# フォントを指定
plt.rcParams['font.family'] = 'Source Han Code JP'

# --- 定数 ---
DATA_FILE = 'tasks.json' # ### 保存するファイル名をJSONに変更

# --- データの保存と読み込み関数 --- ###
def load_tasks():
    """すべての課題データをJSONファイルから読み込む"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {} # ファイルが空などの場合は空の辞書を返す
    return {}

def save_tasks(tasks):
    """すべての課題データをJSONファイルに保存する"""
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, indent=4, ensure_ascii=False, default=str)

# --- 全体のデータを読み込み ---
tasks = load_tasks()

# --- アプリのタイトル ---
st.title('📚 進捗管理アプリ')

# --- サイドバー ---
st.sidebar.header('課題の管理')

# --- 課題の選択 ---
task_names = list(tasks.keys())
active_task_name = st.sidebar.selectbox(
    '表示・記録する課題を選択してください',
    task_names,
    index=0 if task_names else None, # 課題があれば最初のものを選択
    placeholder="課題がありません"
)

# --- 課題の追加 ---
with st.sidebar.expander("新しい課題を追加"):
    with st.form("new_task_form", clear_on_submit=True):
        new_task_name = st.text_input("新しい課題名")
        new_total_pages = st.number_input("総ページ数", min_value=1, step=10)
        new_start_date = st.date_input("開始日", datetime.date.today())
        new_end_date = st.date_input("終了日", datetime.date.today() + datetime.timedelta(days=30))
        
        submitted = st.form_submit_button("課題を追加")
        if submitted:
            if new_task_name and new_task_name not in tasks:
                tasks[new_task_name] = {
                    "settings": {
                        "total_pages": new_total_pages,
                        "start_date": new_start_date.isoformat(), # JSON保存のため文字列に
                        "end_date": new_end_date.isoformat()
                    },
                    "progress": []
                }
                save_tasks(tasks)
                st.success(f'課題「{new_task_name}」を追加しました！')
                st.rerun() # 画面をリフレッシュしてリストを更新
            else:
                st.error("課題名が入力されていないか、すでに存在します。")

# --- 課題の削除 ---
if active_task_name:
    if st.sidebar.button(f'「{active_task_name}」を削除', type="primary"):
        del tasks[active_task_name]
        save_tasks(tasks)
        st.rerun()

# --- メイン画面の処理 ---
if not active_task_name:
    st.info('サイドバーから新しい課題を追加してください。')
    st.stop()

# --- 選択された課題のデータを取得 ---
current_task = tasks[active_task_name]
settings = current_task['settings']
progress_data = current_task['progress']

# 日付文字列をdatetime.dateオブジェクトに変換
start_date = datetime.date.fromisoformat(settings['start_date'])
end_date = datetime.date.fromisoformat(settings['end_date'])
total_pages = settings['total_pages']
for record in progress_data:
    record['date'] = datetime.date.fromisoformat(record['date'])

# --- 進捗入力フォーム ---
st.header(f'「{active_task_name}」の進捗')
with st.form(key='progress_form'):
    progress_date = st.date_input('日付', datetime.date.today())
    pages_done = st.number_input('今日進んだページ数', min_value=0, step=1)
    submit_button = st.form_submit_button(label='進捗を記録')

    if submit_button and pages_done >= 0:
        # 日付を文字列に変換して比較・保存
        progress_date_str = progress_date.isoformat()
        found = False
        for item in progress_data:
            if item['date'].isoformat() == progress_date_str:
                item['pages'] = pages_done
                found = True
                break
        if not found:
            progress_data.append({'date': progress_date, 'pages': pages_done})
        
        progress_data.sort(key=lambda x: x['date'])
        
        # 変更をtasks辞書に反映し、ファイルに保存
        tasks[active_task_name]['progress'] = [
            {'date': r['date'].isoformat(), 'pages': r['pages']} for r in progress_data
        ]
        save_tasks(tasks)
        st.success(f'{progress_date}に{pages_done}ページの進捗を記録しました！')
        st.rerun()

# --- 以降の計算ロジックとグラフ描画はほぼ同じ ---
# (ただし、変数は選択された課題のものを使う)
total_days = (end_date - start_date).days
if total_days <= 0:
    st.warning("期間を1日以上に設定してください。")
    st.stop()

ideal_pace = np.linspace(total_pages, 0, total_days + 1)
ideal_dates = [start_date + datetime.timedelta(days=i) for i in range(total_days + 1)]

actual_pages_remaining = [total_pages]
actual_dates = [start_date]
cumulative_pages_done = 0
for record in sorted(progress_data, key=lambda x: x['date']):
    if start_date <= record['date'] <= end_date:
        cumulative_pages_done += record['pages']
        remaining = total_pages - cumulative_pages_done
        actual_dates.append(record['date'])
        actual_pages_remaining.append(remaining)

today = datetime.date.today()
remaining_days = (end_date - today).days + 1
pages_done_so_far = sum(p['pages'] for p in progress_data)
remaining_pages = total_pages - pages_done_so_far

if remaining_pages <= 0:
    st.balloons()
    st.success('おめでとうございます！この課題は完了しました！🎉')
elif remaining_days > 0:
    new_norma = round(remaining_pages / remaining_days, 1)
    st.subheader(f'期日までに終わらせるためには…')
    st.metric(label="新しい1日のノルマ", value=f"{new_norma} ページ")

    ideal_pages_done_today = total_pages - ideal_pace[min(max(0, (today - start_date).days), len(ideal_pace)-1)]
    diff = pages_done_so_far - ideal_pages_done_today
    if diff > 0:
        st.info(f'予定より約{int(diff)}ページ進んでいます！順調です！')
    else:
        st.warning(f'予定より約{abs(int(diff))}ページ遅れています。頑張りましょう！')

# グラフ描画... (変更なし)
#st.subheader('進捗グラフ')
fig, ax = plt.subplots()
ax.set_facecolor('#1c2541'); fig.set_facecolor("#2b3860"); ax.tick_params(colors='white')
ax.spines['bottom'].set_color('white'); ax.spines['left'].set_color('white')
ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
#plt.title(f'{active_task_name} 進捗', color='white'); plt.ylabel('残りページ数', color='white')
ax.plot(ideal_dates, ideal_pace, 'w--', alpha=0.7, label='理想の進捗')
if len(actual_dates) > 1:
    ax.plot(actual_dates, actual_pages_remaining, 'g-', marker='o', markersize=4, label='実際の進捗')
plt.xticks(rotation=45); plt.tight_layout(); st.pyplot(fig)

# 記録済みデータ表示
if progress_data:
    st.write("---")
    st.write("記録済みの進捗一覧")
    display_df = pd.DataFrame(progress_data)
    st.dataframe(display_df)