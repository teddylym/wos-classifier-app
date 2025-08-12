import streamlit as st
import pandas as pd
import chardet
import io
import plotly.express as px

st.title("Web of Science 데이터 분류 및 분석기")
st.markdown("""
    이 앱은 사용자가 업로드한 Web of Science RAWDATA 파일(CSV 형식)을 읽어와,
    사전에 정의된 키워드 목록을 기반으로 각 문헌을 '핵심 연구', '관련 기술 연구', '검토 필요' 세 가지 범주로 자동 분류합니다.
    분류된 결과는 요약 대시보드로 제공되며, 분류 결과가 추가된 CSV 파일을 다운로드할 수 있습니다.

    **사용 방법:**
    1. 좌측 사이드바의 파일 업로드 섹션에서 Web of Science에서 다운로드한 CSV 파일을 업로드합니다.
    2. 파일이 업로드되면 앱이 자동으로 데이터를 처리하고 분류 결과를 표시합니다.
    3. 분류 결과 요약을 확인하고, 필요한 경우 분류된 데이터를 다운로드합니다.
""")

# Add a file uploader widget
uploaded_file = st.file_uploader("Web of Science RAWDATA 파일 업로드 (CSV 형식)", type=["csv"])

classified_df = None # Initialize classified_df to None

# Check if a file has been uploaded
if uploaded_file is not None:
    st.write("파일이 성공적으로 업로드되었습니다. 데이터를 처리하는 중...")

    # --------------------------------------------------------------------------
    # 2. 데이터 로드 (파일 인코딩 및 구분자 처리 포함)
    # --------------------------------------------------------------------------
    df = None
    try:
        # Read a small portion of the file to detect encoding
        raw_data = uploaded_file.read()
        result = chardet.detect(raw_data[:100000]) # Read up to 100,000 bytes for detection
        detected_encoding = result['encoding']
        st.write(f"감지된 파일 인코딩: {detected_encoding}")

        # Reset file pointer to the beginning after reading for detection
        uploaded_file.seek(0)

        # Try reading with detected encoding and common separators
        common_separators = [',', '\t', ';', '|']
        encodings_to_try = [detected_encoding, 'utf-8', 'cp949', 'latin1', 'utf-8-sig']

        for enc in encodings_to_try:
            for sep in common_separators:
                 try:
                     # Use io.BytesIO to read from the uploaded file object
                     df = pd.read_csv(io.BytesIO(raw_data), sep=sep, encoding=enc)
                     st.write(f"인코딩 '{enc}', 구분자 '{sep}'로 파일을 성공적으로 읽었습니다.")
                     break # Exit separator loop on success
                 except Exception:
                     pass # Try next combination
            if df is not None:
                break # Exit encoding loop on success

    except Exception as e:
        st.error(f"파일 인코딩 감지 또는 파일 읽기 중 오류가 발생했습니다: {e}")
        st.error("파일 형식을 확인하거나 다른 인코딩/구분자를 시도해보세요.")


    if df is not None:
        st.write("데이터 로드 성공. 분류를 진행합니다.")
        # --------------------------------------------------------------------------
        # 3. 분류 기준 설정
        # --------------------------------------------------------------------------
        inclusion_keywords = [
            'user', 'viewer', 'audience', 'streamer', 'consumer', 'participant',
            'behavior', 'experience', 'engagement', 'interaction', 'motivation',
            'psychology', 'social', 'community', 'cultural', 'society',
            'commerce', 'marketing', 'business', 'brand', 'purchase', 'monetization',
            'education', 'learning', 'influencer'
        ]

        exclusion_keywords = [
            'protocol', 'network coding', 'wimax', 'ieee 802.16', 'mac layer',
            'packet dropping', 'bandwidth', 'fec', 'arq', 'goodput',
            'sensor data', 'geoscience', 'environmental data', 'wlan',
            'ofdm', 'error correction', 'tcp', 'udp', 'network traffic'
        ]

        # --------------------------------------------------------------------------
        # 4. 분류 함수 정의
        # --------------------------------------------------------------------------
        def classify_article(row):
            # Web of Science 필드명 기준: TI(제목), AB(초록), DE(저자 키워드), ID(Keywords Plus)
            # 원본 데이터 열 이름이 다를 경우를 대비하여 get() 사용 및 None 처리
            title = str(row.get('TI', '')).lower()
            abstract = str(row.get('AB', '')).lower()
            author_keywords = str(row.get('DE', '')).lower()
            keywords_plus = str(row.get('ID', '')).lower()
            article_title_col = str(row.get('Article Title', '')).lower() # 'Article Title' 열 추가 확인
            abstract_col = str(row.get('Abstract', '')).lower() # 'Abstract' 열 추가 확인
            author_keywords_col = str(row.get('Author Keywords', '')).lower() # 'Author Keywords' 열 추가 확인
            keywords_plus_col = str(row.get('Keywords Plus', '')).lower() # 'Keywords Plus' 열 추가 확인


            # Web of Science에서 downloaded files often have different column names, so consider multiple columns together
            full_text = title + ' ' + abstract + ' ' + author_keywords + ' ' + keywords_plus + ' ' + \
                        article_title_col + ' ' + abstract_col + ' ' + author_keywords_col + ' ' + keywords_plus_col

            # Apply exclusion criteria first
            if any(keyword in full_text for keyword in exclusion_keywords):
                return '관련 기술 연구'

            # Apply inclusion criteria
            if any(keyword in full_text for keyword in inclusion_keywords):
                return '핵심 연구'

            # If neither applies, it requires review
            return '검토 필요'

        # --------------------------------------------------------------------------
        # 5. 분류 실행
        # --------------------------------------------------------------------------
        # Run classification before renaming columns in case original column names are not 'TI', 'AB', 'DE', 'ID'
        classified_df = df.copy() # Create a copy to store classification results
        classified_df['Classification'] = classified_df.apply(classify_article, axis=1)

        st.write("데이터 분류가 완료되었습니다.")

        # --------------------------------------------------------------------------
        # 6. 분류 결과 요약 대시보드 표시
        # --------------------------------------------------------------------------
        st.subheader("## 분류 결과 요약:")
        if classified_df is not None and 'Classification' in classified_df.columns:
            classification_counts = classified_df['Classification'].value_counts()

            # Display as bar chart
            st.bar_chart(classification_counts)

            # Display as table
            st.write("분류별 문헌 수:")
            st.write(classification_counts)

            # Optional: Display as a pie chart using Plotly for interactivity
            try:
                fig = px.pie(classification_counts, values=classification_counts.values, names=classification_counts.index, title='분류 결과 비율')
                st.plotly_chart(fig)
            except Exception as e:
                 st.error(f"파이 차트 생성 중 오류가 발생했습니다: {e}")


        else:
            st.info("분류된 데이터가 없습니다.")

        # --------------------------------------------------------------------------
        # 7. 분류된 결과 파일 다운로드 링크 제공
        # --------------------------------------------------------------------------
        if classified_df is not None and 'Classification' in classified_df.columns:
            csv_buffer = io.StringIO()
            classified_df.to_csv(csv_buffer, index=False, encoding='utf-8-sig')
            csv_bytes = csv_buffer.getvalue().encode('utf-8-sig')

            st.download_button(
                label="분류된 데이터 다운로드 (CSV)",
                data=csv_bytes,
                file_name='wos_classified.csv',
                mime='text/csv'
            )

    else:
        st.error("데이터 로드에 실패하여 분류를 진행할 수 없습니다. 파일 형식을 다시 확인해주세요.")

else:
    st.info("분류를 시작하려면 Web of Science RAWDATA 파일을 업로드해주세요.")
