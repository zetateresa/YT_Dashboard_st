# -*- coding: utf-8 -*-
"""
Spyder 编辑器

这是一个临时脚本文件。
"""
# import libs
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from datetime import datetime

# define functions
def style_negative(v, props=''):
    """style negative values in dataframe"""
    try:
        return props if v < 0 else None
    except:
        pass

def style_positive(v, props=''):
    """style positive values in dataframe"""
    try:
        return props if v > 0 else None
    except:
        pass        
    
def audience_simple(country):
    """show top countries"""
    if country == 'US':
        return 'USA'
    elif country == 'IN':
        return 'India'
    else:
        return 'Other'
    

# load data
# @st.cache已过时
@st.cache_data
def load_data():
    df_agg = pd.read_csv('Aggregated_Metrics_By_Video.csv').iloc[1:,:]
    # 重新命名列名
    df_agg.columns = ['Video', 'Video title', 'Video publish time', 'Comments added', 'Shares', 'Dislikes', 'Likes',
                      'Subscribers lost', 'Subscribers gained', 'RPM(USD)', 'CPM(USD)', 'Average % viewed', 'Average view duration',
                      'Views', 'Watch time (hours)', 'Subscribers', 'Your estimated revenue (USD)', 'Impressions', 'Impressions click-through rate (%)']
    
    # 原先代码中因缺少, format="%b %d, %Y"而报错
    df_agg['Video publish time'] = pd.to_datetime(df_agg['Video publish time'], format="%b %d, %Y")
    
    # # 单个日期字符串转换
    # date_str = "May 9, 2020"
    # date_time = pd.to_datetime(date_str)
    # print(date_time)  # 输出：2020-05-09 00:00:00
    # print(type(date_time))  # 输出：<class 'pandas._libs.tslibs.timestamps.Timestamp'>
    
    # 使用apply()方法对该列的每个元素应用一个匿名函数（lambda），将Average view duration列的字符串格式时间（如"01:23:45"）转换为datetime类型的时间对象
    df_agg['Average view duration'] = df_agg['Average view duration'].apply(lambda x: datetime.strptime(x, '%H:%M:%S'))
    # 观看的秒数时长
    df_agg['Avg_duration_sec'] = df_agg['Average view duration'].apply(lambda x: x.second + x.minute*60 + x.hour*3600)
    
    # 评估参与度                                                                   
    df_agg['Engagement_ratio'] = (df_agg['Comments added'] + df_agg['Shares'] + df_agg['Dislikes'] + df_agg['Likes']) / df_agg['Views']      
                                                       
    # 评估观看次数与订阅数增加之间的关系（视频吸引订阅的能力），数字越小能力越强
    df_agg['Views / sub gained'] = df_agg['Views'] / df_agg['Subscribers gained']
    
    # df_agg 中所有行将按照视频发布时间从新到旧的顺序重新排列
    df_agg.sort_values('Video publish time', ascending = False, inplace = True)
    
    # load data
    df_agg_sub = pd.read_csv('Aggregated_Metrics_By_Country_And_Subscriber_Status.csv')
    
    # load data
    df_comments = pd.read_csv('All_Comments_Final.csv')
    
    # load data
    df_time = pd.read_csv('Video_Performance_Over_Time.csv')
    
    df_time["Date"] = df_time["Date"].str.replace("Sept", "Sep")
    df_time['Date'] = pd.to_datetime(df_time['Date'], format="%d %b %Y")
    
    return df_agg, df_agg_sub, df_comments, df_time

df_agg, df_agg_sub, df_comments, df_time=load_data()


# engineer data
df_agg_diff = df_agg.copy()

# # 获取列数
# column_count = df_agg_diff.shape[1]
# print(f"数据的列数为：{column_count}")

# 注意：是months，而不是month
metric_date_12mo = df_agg_diff['Video publish time'].max() - pd.DateOffset(months = 12)

filtered_df = df_agg_diff[df_agg_diff['Video publish time'] >= metric_date_12mo]
median_agg = filtered_df.select_dtypes(include=['number']).median()

# 检查每一列数据是否是数值型
numeric_cols = np.array((df_agg_diff.dtypes == 'float64') | (df_agg_diff.dtypes == 'int64'))
df_agg_diff.iloc[:, numeric_cols] = (df_agg_diff.iloc[:, numeric_cols] - median_agg).div(median_agg)


# merge daily data with publish data to get delta
df_time_diff = pd.merge(df_time, df_agg.loc[:, ['Video', 'Video publish time']], left_on = 'External Video ID', right_on = 'Video')
df_time_diff['days_published'] = (df_time_diff['Date'] - df_time_diff['Video publish time']).dt.days

# get last 12 months of data rather than all data
date_12mo = df_agg['Video publish time'].max() - pd.DateOffset(months = 12)
df_time_diff_yr = df_time_diff[df_time_diff['Video publish time'] >= date_12mo]

# get daily view data (first 30), median & percentiles
views_days = pd.pivot_table(df_time_diff_yr, index = 'days_published', values = 'Views', aggfunc = [np.mean, np.median, lambda x: np.percentile(x, 80), lambda x:np.percentile(x, 20)]).reset_index()
views_days.columns = ['days_published', 'mean_views', 'median_views', '80pct_views', '20pct_views']
views_days = views_days[views_days['days_published'].between(0,30)]
views_cumulative = views_days.loc[:, ['days_published', 'median_views', '80pct_views', '20pct_views']]
views_cumulative.loc[:, ['median_views', '80pct_views', '20pct_views']] = views_cumulative.loc[:, ['median_views', '80pct_views', '20pct_views']].cumsum()


# What metrics will be relevant?
# Difference from baseline
# Percent change by video

# build dashboard
add_sidebar = st.sidebar.selectbox('Aggregate or Individual Video', ('Aggregate Metrics', 'Individual Video Analysis'))

# Total Picture
if add_sidebar == 'Aggregate Metrics':
    df_agg_metrics = df_agg[['Video publish time', 'Views', 'Likes', 'Subscribers', 'Shares', 'Comments added', 'RPM(USD)', 'Average % viewed',
                            'Avg_duration_sec', 'Engagement_ratio', 'Views / sub gained']]
    metric_date_6mo = df_agg_metrics['Video publish time'].max() - pd.DateOffset(months = 6)
    metric_date_12mo = df_agg_metrics['Video publish time'].max() - pd.DateOffset(months = 12)
    
    filtered_df_6mo = df_agg_metrics[df_agg_metrics['Video publish time'] >= metric_date_6mo]
    metric_medians6mo = filtered_df_6mo.select_dtypes(include=['number']).median()
    
    filtered_df_12mo = df_agg_metrics[df_agg_metrics['Video publish time'] >= metric_date_12mo]
    metric_medians12mo = filtered_df_12mo.select_dtypes(include=['number']).median()
    
    # # 显示控件
    # st.metric('Views', metric_medians6mo['Views'], 500)
    
    col1, col2, col3, col4, col5 = st.columns(5)
    columns = [col1, col2, col3, col4, col5]
    
    count = 0
    for i in metric_medians6mo.index:
        with columns[count]:
            delta = (metric_medians6mo[i] - metric_medians12mo[i]) / metric_medians12mo[i]
            st.metric(label = i, value = round(metric_medians6mo[i], 1), delta = "{:.2%}".format(delta))
            count += 1
            if count >= 5:
                count = 0
    
    df_agg_diff['Publish_date'] = df_agg_diff['Video publish time'].apply(lambda x: x.date())
    df_agg_diff_final = df_agg_diff.loc[:, ['Video title', 'Publish_date', 'Views', 'Likes', 'Subscribers', 'Shares', 'Comments added', 'RPM(USD)', 'Average % viewed', 
                                            'Avg_duration_sec', 'Engagement_ratio', 'Views / sub gained']]
    
    # 将数值类型的列提取出来，设置格式：小数格式化为百分数，有效小数位为1
    df_agg_numeric_lst = df_agg_diff_final.select_dtypes(include=['number']).median().index.tolist()
    df_to_pct = {}
    for i in df_agg_numeric_lst:
        df_to_pct[i] = '{:.1%}'.format
    
    
    # 将正的数字显示为绿色，将负的数字显示为红色; 将小数格式化为百分数，有效小数位为1
    st.dataframe(df_agg_diff_final.style.hide().applymap(style_negative, props = 'color:red;').applymap(style_positive, props = 'color:green;').format(df_to_pct))
    
if add_sidebar == 'Individual Video Analysis':
    videos = tuple(df_agg['Video title'])
    video_select = st.selectbox('Pick A Video', videos)
    
    agg_filtered = df_agg[df_agg['Video title'] == video_select]
    agg_sub_filtered = df_agg_sub[df_agg_sub['Video Title'] == video_select]
    agg_sub_filtered['Country'] = agg_sub_filtered['Country Code'].apply(audience_simple)
    agg_sub_filtered.sort_values('Is Subscribed', inplace = True)
    
    # 对选中的视频进行分析作图，横坐标为观看次数，纵坐标为是否订阅，用不同颜色显示用户国别
    fig = px.bar(agg_sub_filtered, x = 'Views', y = 'Is Subscribed', color = 'Country', orientation='h')
    # 显示图像
    st.plotly_chart(fig)
    
    
    # individual video
    agg_time_filtered = df_time_diff[df_time_diff['Video Title'] == video_select]
    first_30 = agg_time_filtered[agg_time_filtered['days_published'].between(0,30)]
    first_30 = first_30.sort_values('days_published')
    
    # 调用plotly库的图像函数
    fig2 = go.Figure()
    
    # 增加曲线
    fig2.add_trace(go.Scatter(x=views_cumulative['days_published'], y=views_cumulative['20pct_views'],
                    mode='lines',
                    name='20th percentile', line=dict(color='purple', dash ='dash')))
    fig2.add_trace(go.Scatter(x=views_cumulative['days_published'], y=views_cumulative['median_views'],
                        mode='lines',
                        name='50th percentile', line=dict(color='black', dash ='dash')))
    fig2.add_trace(go.Scatter(x=views_cumulative['days_published'], y=views_cumulative['80pct_views'],
                        mode='lines', 
                        name='80th percentile', line=dict(color='royalblue', dash ='dash')))
    fig2.add_trace(go.Scatter(x=first_30['days_published'], y=first_30['Views'].cumsum(),
                        mode='lines', 
                        name='Current Video' ,line=dict(color='firebrick',width=4)))
    
    # 设置图像标题、坐标名称
    fig2.update_layout(title='View comparison first 30 days',
                   xaxis_title='Days Since Published',
                   yaxis_title='Cumulative views')
    # 显示图像
    st.plotly_chart(fig2)