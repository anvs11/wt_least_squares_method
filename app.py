import csv
from pathlib import Path
from zipfile import BadZipFile

import streamlit as st

from src.calculations import analyze
from src.data_io import builtin, read_data, summary, workbook
from src.models import TYPES
from src.visualization import diagram, number, equation

st.set_page_config(page_title="ГДИС · Анализ скважин", layout="wide")
state = st.session_state
if "data" not in state:
    state.data = builtin()
    state.draft = state.data
    state.version = 0
    state.units = ("", "")

dark = st.context.theme.type == "dark"
card = "#182438" if dark else "#ffffff"
muted = "#a9bad3" if dark else "#5b708d"
st.html(f"""<style>
.stMainBlockContainer {{max-width:1220px;padding:1.6rem 3% 3rem}}
header[data-testid="stHeader"] {{background:transparent;height:0}}
.st-key-chart,.st-key-results,[data-testid="stForm"] {{
 background:{card};border-color:#8194b52e!important;border-radius:16px}}
.brand {{display:flex;align-items:center;gap:14px;font-weight:750;font-size:26px;letter-spacing:-.7px}}
.brand small {{color:{muted};font-weight:400;font-size:16px;letter-spacing:0;border-left:1px solid #8797ae60;padding-left:15px}}
.st-key-nav [role=radiogroup] {{gap:1.6rem;border-bottom:1px solid #859bb940}}
.st-key-nav label {{padding:6px 1px 12px!important;margin:0!important;color:{muted};border-bottom:3px solid transparent}}
.st-key-nav label>div:first-child,.st-key-nav label>span:first-child:has(input) {{position:absolute;opacity:0;width:1px}}
.st-key-nav label:focus-within {{outline:1px dotted currentColor}}
.brand:before {{content:"↗";background:#2065dc;color:white;display:grid;place-items:center;width:39px;height:39px;border-radius:11px}}
.modebar-group {{background:transparent!important}}
.modebar-btn path {{fill:{muted}!important}}
.modebar-btn:hover path,.modebar-btn.active path {{fill:#3989fc!important}}
[data-testid="stFileUploaderDropzone"] button+div {{display:none}}
[data-testid="stFileUploader"] button p,[data-testid="stFileUploader"] small {{font-size:0}}
[data-testid="stFileUploader"] button p:after {{content:"Выбрать файл";font-size:14px}}
[data-testid="stFileUploader"] small:after {{content:"CSV или XLSX до 200 МБ";font-size:13px}}
.st-key-nav label:has(input:checked) {{color:{"#75b2ff" if dark else "#155fd3"};border-bottom-color:#327bff}}
.st-key-nav label p {{font-size:16px;font-weight:600}}
.stat {{background:{card};border:1px solid #8194b52e;border-radius:15px;padding:16px 21px;display:flex;align-items:center;gap:16px}}
.stat b {{display:grid;place-items:center;width:44px;height:44px;border-radius:13px;font-size:21px}}
.stat span {{font-size:14px;color:{muted}}}
.stat strong {{display:block;font-size:clamp(20px,2vw,29px);font-variant-numeric:tabular-nums;letter-spacing:-.6px}}
.meta {{color:{muted};font-size:15px;display:flex;align-items:center;gap:18px}}
.tag {{color:{"#54dfbe" if dark else "#087663"};background:#22b9951c;padding:6px 13px;border-radius:30px;font-weight:600}}
h3 {{font-size:1.25rem!important;padding:0!important}}
@media(max-width:700px) {{.brand small {{font-size:13px}}.st-key-nav [role=radiogroup] {{gap:5px 15px}}}}
</style>
<div class="brand">ГДИС <small>Анализ стационарных режимов</small></div>""")

pages = ["Анализ скважины", "Сравнение скважин", "Исходные данные", "Методика расчёта"]
page = st.radio("Раздел", pages, horizontal=True, label_visibility="collapsed", key="nav")


def export(results):
    st.download_button("Скачать Excel", workbook(results, *state.units), "ГДИС.xlsx",
                       icon=":material/download:", type="primary", on_click="ignore", width="stretch")


def plot(results, compare=False):
    for r in results:
        for note in r.warnings:
            st.warning(f"{r.name} · {note}")
    with st.container(border=True, key="chart"):
        st.subheader("Сравнение индикаторных диаграмм" if compare else "Индикаторная диаграмма")
        st.plotly_chart(diagram(results, *state.units, dark, compare), theme=None,
                        config={"displaylogo": False, "displayModeBar": True,
                                "modeBarButtonsToRemove": ["lasso2d", "select2d"],
                                "toImageButtonOptions": {"format": "png", "scale": 3,
                                                         "filename": "ГДИС"}})


def analysis(wells):
    left, middle, right = st.columns([1.2, 2.4, 1], vertical_alignment="center")
    with left:
        name = st.selectbox("Скважина", list(wells), format_func=lambda k: f"Скважина {k}",
                            label_visibility="collapsed")
    r = wells[name]
    middle.html(f'<div class="meta"><span class="tag">{r.kind}</span>Режимов · {len(r.modes)}</div>')
    with right:
        export([r])
    metrics = [("A", "Линейное сопротивление", number(r.a), "#317cf2"),
               ("B", "Нелинейное сопротивление", number(r.b), "#9360ed"),
               ("R²", "Коэффициент детерминации", number(r.r2, 6), "#139e8d")]
    for col, (key, title, value, color) in zip(st.columns(3), metrics):
        col.html(f"""<div class="stat"><b style="color:{color};background:{color}18">{key}</b>
                  <div><span>{title}</span><strong>{value}</strong></div></div>""")
    plot([r])
    with st.container(border=True, key="results"):
        st.subheader("Уравнение Адамова")
        lhs = "Pпл² − Pзаб²" if r.kind == TYPES[0] else "Pзаб² − Pпл²"
        st.write(f"**{lhs} = ({equation(r)})·Q**")
        st.caption(f"SSE = {r.sse:.8g}　 ·　 RMSE = {r.rmse:.8g}")
        if any(state.units):
            st.text(f"Единицы давления — {state.units[0] or 'не заданы'}, Q — {state.units[1] or 'не заданы'}")
        st.subheader("Данные по режимам")
        st.dataframe(r.modes.iloc[:, 2:], hide_index=True,
                     column_config={k: st.column_config.NumberColumn(format="%.9g")
                                    for k in ["ΔP²", "y", "ŷ", "ε", "ε²"]})


def comparison(wells):
    kind = st.radio("Тип скважины", ["Все", *TYPES], horizontal=True)
    names = [k for k, r in wells.items() if kind in ["Все", r.kind]]
    selected = st.multiselect("Скважины", names, default=names[:4], placeholder="Выберите скважины")
    results = [wells[k] for k in selected]
    if results:
        plot(results, True)
        st.subheader("Сводные показатели")
        st.dataframe(summary(results), hide_index=True, column_config={
            k: st.column_config.NumberColumn(format="%.9g") for k in ["A", "B", "R²", "SSE", "RMSE"]})
        export(results)


def replace_draft(df):
    state.draft = df
    state.version += 1


def editor():
    st.subheader("Исходные данные")
    st.caption("Изменения действуют в текущем сеансе. Для новой скважины добавьте строки с одним идентификатором и разными номерами режимов.")
    with st.expander("Импорт CSV или Excel и шаблон"):
        st.download_button("Скачать шаблон CSV", builtin().head(2).to_csv(index=False).encode("utf-8-sig"),
                           "Шаблон.csv", on_click="ignore")
        st.caption("CSV в UTF-8 или первый лист XLSX, до 200 МБ. В редактор попадут шесть столбцов шаблона. Импорт заменяет черновик.")
        file = st.file_uploader("Загрузите файл", type=["csv", "xlsx"])
        if st.button("Загрузить в редактор", disabled=file is None):
            try:
                replace_draft(read_data(file.getvalue(), file.name))
            except (ValueError, BadZipFile, KeyError, OSError, SyntaxError, csv.Error) as exc:
                st.error(f"Не удалось прочитать файл. Проверьте формат и заголовки. {exc}")
    a, b = st.columns(2)
    a.button("Вернуть встроенные A–J в редактор", on_click=replace_draft, args=(builtin(),))
    b.button("Отменить правки", on_click=replace_draft, args=(state.data,))
    with st.form(f"edit{state.version}"):
        a, b = st.columns(2)
        p = a.text_input("Единица давления", state.units[0], placeholder="Не задана")
        q = b.text_input("Единица дебита", state.units[1], placeholder="Не задана")
        st.caption("Единицы используются только для подписей. Десятичный разделитель — точка или запятая.")
        edited = st.data_editor(state.draft, num_rows="dynamic", hide_index=True, height=440,
                                column_config={"Тип": st.column_config.SelectboxColumn(options=TYPES)})
        submit = st.form_submit_button("Проверить и применить", type="primary")
    if submit:
        try:
            wells = analyze(edited)
        except ValueError as exc:
            st.error(str(exc))
        else:
            state.data = edited.copy()
            replace_draft(state.data)
            state.units = (p, q)
            st.success(f"Данные применены. Скважин — {len(wells)}, режимов — {len(edited)}.")
            for r in wells.values():
                for note in r.warnings:
                    st.warning(f"{r.name} · {note}")
    export(list(analyze(state.data).values()))


if page == pages[0]:
    analysis(analyze(state.data))
elif page == pages[1]:
    comparison(analyze(state.data))
elif page == pages[2]:
    editor()
else:
    st.markdown(Path(__file__).with_name("method.md").read_text(encoding="utf-8"))
