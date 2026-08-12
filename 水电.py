import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os

st.set_page_config(page_title="机场能耗分析系统", layout="wide", page_icon="📊")

# 初始化session state
if 'data' not in st.session_state:
    st.session_state.data = {}


def parse_excel(file_path, year):
    """解析Excel能耗数据"""
    df_raw = pd.read_excel(file_path, header=None)

    months = ['一月份', '二月份', '三月份', '四月份', '五月份', '六月份',
              '七月份', '八月份', '九月份', '十月份', '十一月份', '十二月份']

    # 解析电费数据
    ele_areas = ['机场公司', '技保楼', '民航新家园1号航空酒店', '民航新家园2号宿舍楼',
                 '一级泵房', '二级泵房', '老气象站']
    electric_data = {}

    for i, month in enumerate(months):
        row_idx = None
        for idx, row in df_raw.iterrows():
            if row.astype(str).str.contains(month, na=False).any():
                row_idx = idx
                break
        if row_idx is not None:
            row_data = df_raw.iloc[row_idx].values
            month_data = {}
            col_offset = 2
            for area in ele_areas:
                try:
                    kwh = float(row_data[col_offset]) if col_offset < len(row_data) else 0
                    fee = float(row_data[col_offset + 1]) if col_offset + 1 < len(row_data) else 0
                    month_data[area + '_电量'] = kwh
                    month_data[area + '_电费'] = fee
                    col_offset += 2
                except:
                    month_data[area + '_电量'] = 0
                    month_data[area + '_电费'] = 0
            electric_data[month] = month_data

    ele_df = pd.DataFrame(electric_data).T

    # 解析水费数据
    water_areas = ['机场公司', '技保楼', '民航新家园']
    water_data = {}
    water_start = False

    for idx, row in df_raw.iterrows():
        row_str = row.astype(str).str.cat(sep=' ')
        if '水' in row_str and '月份' in row_str:
            water_start = True
            continue
        if water_start:
            for month in months:
                if month in row_str:
                    row_data = row.values
                    month_data = {}
                    col_offset = 2
                    for area in water_areas:
                        try:
                            ton = float(row_data[col_offset]) if col_offset < len(row_data) else 0
                            fee = float(row_data[col_offset + 1]) if col_offset + 1 < len(row_data) else 0
                            month_data[area + '_水量'] = ton
                            month_data[area + '_水费'] = fee
                            col_offset += 2
                        except:
                            month_data[area + '_水量'] = 0
                            month_data[area + '_水费'] = 0
                    water_data[month] = month_data
                    break
            if '气' in row_str and '月份' in row_str:
                break

    water_df = pd.DataFrame(water_data).T

    # 解析气费数据
    gas_areas = ['制冷站', '食堂']
    gas_data = {}
    gas_start = False

    for idx, row in df_raw.iterrows():
        row_str = row.astype(str).str.cat(sep=' ')
        if '气' in row_str and '月份' in row_str:
            gas_start = True
            continue
        if gas_start:
            for month in months:
                if month in row_str:
                    row_data = row.values
                    month_data = {}
                    col_offset = 2
                    for area in gas_areas:
                        try:
                            vol = float(row_data[col_offset]) if col_offset < len(row_data) else 0
                            fee = float(row_data[col_offset + 1]) if col_offset + 1 < len(row_data) else 0
                            month_data[area + '_气量'] = vol
                            month_data[area + '_气费'] = fee
                            col_offset += 2
                        except:
                            month_data[area + '_气量'] = 0
                            month_data[area + '_气费'] = 0
                    gas_data[month] = month_data
                    break
            if '合计' in row_str and len(gas_data) >= 12:
                break

    gas_df = pd.DataFrame(gas_data).T

    return {'电': ele_df, '水': water_df, '气': gas_df}


# 侧边栏
with st.sidebar:
    st.title("📂 数据导入")
    uploaded_files = st.file_uploader("上传年度能耗Excel文件", type=['xlsx', 'xls'], accept_multiple_files=True)

    if uploaded_files:
        for file in uploaded_files:
            # 从文件名提取年份
            filename = file.name
            year = None
            for y in range(2020, 2030):
                if str(y) in filename:
                    year = str(y)
                    break
            if not year:
                year = st.text_input(f"请输入 {filename} 对应年份:", key=filename)
            if year:
                if year not in st.session_state.data:
                    st.session_state.data[year] = parse_excel(file, year)
                    st.success(f"✅ {year}年数据导入成功")

    st.divider()
    st.caption("已导入年份：" + ", ".join(sorted(st.session_state.data.keys())) if st.session_state.data else "暂无数据")

# 主页面
st.title("🏢 机场水电气能耗分析系统")

if not st.session_state.data:
    st.info("👈 请在左侧上传Excel文件开始分析")
    st.stop()

years = sorted(st.session_state.data.keys())

# 筛选栏
col1, col2, col3 = st.columns(3)
with col1:
    selected_year = st.selectbox("选择年份", years, index=len(years) - 1)
with col2:
    energy_type = st.selectbox("能源类型", ["电", "水", "气"])
with col3:
    chart_type = st.selectbox("图表类型", ["月度趋势", "区域占比", "年度对比"])

df = st.session_state.data[selected_year][energy_type]

# 数据概览卡片
st.subheader("📈 年度数据概览")

amount_cols = [c for c in df.columns if '量' in c]
fee_cols = [c for c in df.columns if '费' in c]

total_amount = df[amount_cols].sum().sum()
total_fee = df[fee_cols].sum().sum()
peak_month = df[amount_cols].sum(axis=1).idxmax()
peak_value = df[amount_cols].sum(axis=1).max()

unit_map = {'电': '度', '水': '吨', '气': '立方米'}
unit = unit_map[energy_type]

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"全年总用量", f"{total_amount:,.0f} {unit}")
c2.metric("全年总费用", f"{total_fee:,.2f} 元")
c3.metric("峰值月份", peak_month)
c4.metric("峰值用量", f"{peak_value:,.0f} {unit}")

# 图表展示
st.subheader("📊 可视化分析")

if chart_type == "月度趋势":
    # 双轴图：用量+费用
    months = [m.replace('月份', '') for m in df.index]
    total_amount_monthly = df[amount_cols].sum(axis=1).values
    total_fee_monthly = df[fee_cols].sum(axis=1).values

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=months, y=total_amount_monthly, name=f'用量({unit})',
               marker_color='#4A90D9', opacity=0.7),
        secondary_y=False
    )
    fig.add_trace(
        go.Scatter(x=months, y=total_fee_monthly, name='费用(元)',
                   mode='lines+markers', line=dict(color='#E74C3C', width=2)),
        secondary_y=True
    )
    fig.update_layout(
        title=f'{selected_year}年{energy_type}能耗月度趋势',
        hovermode='x unified',
        height=500
    )
    fig.update_yaxes(title_text=f'用量({unit})', secondary_y=False)
    fig.update_yaxes(title_text='费用(元)', secondary_y=True)
    st.plotly_chart(fig, use_container_width=True)

elif chart_type == "区域占比":
    area_totals = df[amount_cols].sum()
    labels = [c.replace(f'_{energy_type[:1]}量', '') for c in amount_cols]

    # 过滤0值
    valid = [(l, v) for l, v in zip(labels, area_totals.values) if v > 0]
    labels = [x[0] for x in valid]
    values = [x[1] for x in valid]

    fig = go.Figure(data=[go.Pie(
        labels=labels, values=values,
        hole=0.4,
        textinfo='label+percent',
        marker=dict(colors=['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD'])
    )])
    fig.update_layout(title=f'{selected_year}年各区域{energy_type}用量占比', height=500)
    st.plotly_chart(fig, use_container_width=True)

elif chart_type == "年度对比":
    if len(years) < 2:
        st.warning("请导入至少2年数据进行对比")
    else:
        yearly_amount = []
        yearly_fee = []
        for y in years:
            d = st.session_state.data[y][energy_type]
            yearly_amount.append(d[amount_cols].sum().sum())
            yearly_fee.append(d[fee_cols].sum().sum())

        # 计算同比
        yoy_amount = [(yearly_amount[i] - yearly_amount[i - 1]) / yearly_amount[i - 1] * 100
                      for i in range(1, len(yearly_amount))]

        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Bar(x=years, y=yearly_amount, name=f'用量({unit})',
                   marker_color='#4A90D9'),
            secondary_y=False
        )
        fig.add_trace(
            go.Scatter(x=years[1:], y=yoy_amount, name='同比增长率(%)',
                       mode='lines+markers', line=dict(color='#E67E22', width=2)),
            secondary_y=True
        )
        fig.update_layout(title='各年度能耗总量对比', height=500)
        fig.update_yaxes(title_text=f'总用量({unit})', secondary_y=False)
        fig.update_yaxes(title_text='同比增长率(%)', secondary_y=True, ticksuffix='%')
        st.plotly_chart(fig, use_container_width=True)

# 数据明细
with st.expander("📋 查看详细数据表格"):
    st.dataframe(df.style.format("{:,.2f}"), use_container_width=True)

    csv = df.to_csv().encode('utf-8-sig')
    st.download_button(
        label="📥 导出当前数据为CSV",
        data=csv,
        file_name=f'{selected_year}年{energy_type}能耗数据.csv',
        mime='text/csv'
    )

# 年度汇报总览
st.divider()
st.subheader("📑 一键生成年度汇报")

if st.button("生成完整年度分析报告", type="primary"):
    col_a, col_b = st.columns(2)

    with col_a:
        # 三项费用对比
        ele_fee = st.session_state.data[selected_year]['电'][
            [c for c in st.session_state.data[selected_year]['电'].columns if '电费' in c]].sum().sum()
        water_fee = st.session_state.data[selected_year]['水'][
            [c for c in st.session_state.data[selected_year]['水'].columns if '水费' in c]].sum().sum()
        gas_fee = st.session_state.data[selected_year]['气'][
            [c for c in st.session_state.data[selected_year]['气'].columns if '气费' in c]].sum().sum()

        fig1 = go.Figure(data=[go.Pie(
            labels=['电费', '水费', '气费'], values=[ele_fee, water_fee, gas_fee],
            hole=0.4, marker=dict(colors=['#FF6B6B', '#4ECDC4', '#45B7D1'])
        )])
        fig1.update_layout(title=f'{selected_year}年各项能耗费用占比')
        st.plotly_chart(fig1, use_container_width=True)

    with col_b:
        # 机场公司综合能耗
        ele = st.session_state.data[selected_year]['电']['机场公司_电量'] / 1000
        water = st.session_state.data[selected_year]['水']['机场公司_水量']
        gas = st.session_state.data[selected_year]['气']['制冷站_气量'] / 10
        months_short = [m.replace('月份', '') for m in df.index]

        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=months_short, y=ele, name='用电(千度)', mode='lines+markers'))
        fig2.add_trace(go.Scatter(x=months_short, y=water, name='用水(吨)', mode='lines+markers'))
        fig2.add_trace(go.Scatter(x=months_short, y=gas, name='用气(十立方)', mode='lines+markers'))
        fig2.update_layout(title=f'{selected_year}年机场公司月度能耗综合', height=400)
        st.plotly_chart(fig2, use_container_width=True)

    # 关键指标汇总
    st.subheader("📌 关键指标汇总")
    total_all = ele_fee + water_fee + gas_fee
    col_d1, col_d2, col_d3, col_d4 = st.columns(4)
    col_d1.metric("能耗总费用", f"{total_all / 10000:.2f} 万元")
    col_d2.metric("电费占比", f"{ele_fee / total_all * 100:.1f}%")
    col_d3.metric("水费占比", f"{water_fee / total_all * 100:.1f}%")
    col_d4.metric("气费占比", f"{gas_fee / total_all * 100:.1f}%")
