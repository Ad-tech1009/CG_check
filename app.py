import streamlit as st
import pandas as pd
import numpy as np

def load_dataframe(uploaded_file):
    """
    Reads an uploaded file (CSV or Excel) and returns a pandas DataFrame.
    """
    if uploaded_file.name.endswith('.csv'):
        return pd.read_csv(uploaded_file)
    else:
        return pd.read_excel(uploaded_file)

def find_column_name(df, aliases):
    """
    Finds the actual column name in a DataFrame from a list of possible aliases.
    """
    for col in df.columns:
        normalized_col = col.lower().replace(" ", "").replace("_", "")
        if normalized_col in aliases:
            return col
    return None

def main():
    st.set_page_config(page_title="CGPA Discrepancy Checker", layout="wide")
    st.title("🎓 CGPA Discrepancy Checker")
    st.markdown("Upload two files (**Excel or CSV**) to compare student CGPA data and find any inconsistencies.")

    REG_NO_ALIASES = ['regno', 'regno.', 'registrationnumber', 'regnno', 'registrationno', 'Registration No.']
    CGPA_ALIASES = ['cgpa', 'cg', 'cumulativegrade', 'CGPA']

    col1, col2 = st.columns(2)
    with col1:
        real_data_file = st.file_uploader("📂 **Upload the Master (Real) Data Sheet**", type=['xlsx', 'xls', 'csv'])

    with col2:
        user_data_file = st.file_uploader("📄 **Upload the User Data Sheet to Verify**", type=['xlsx', 'xls', 'csv'])

    if st.button("🔍 Find Discrepancies", use_container_width=True):
        if real_data_file and user_data_file:
            with st.spinner('Processing files and comparing data...'):
                try:
                    df_real = load_dataframe(real_data_file)
                    df_user = load_dataframe(user_data_file)

                    df_user['Original Row Number'] = df_user.index + 2

                    real_reg_col = find_column_name(df_real, REG_NO_ALIASES)
                    real_cgpa_col = find_column_name(df_real, CGPA_ALIASES)
                    user_reg_col = find_column_name(df_user, REG_NO_ALIASES)
                    user_cgpa_col = find_column_name(df_user, CGPA_ALIASES)

                    if not all([real_reg_col, real_cgpa_col, user_reg_col, user_cgpa_col]):
                        st.error("Error: Could not automatically detect the required columns (Registration Number and CGPA) in one or both files.")
                        return

                    df_real_prep = df_real[[real_reg_col, real_cgpa_col]].rename(columns={
                        real_reg_col: 'Registration No', real_cgpa_col: 'Real CGPA'
                    })
                    df_user_prep = df_user[[user_reg_col, user_cgpa_col, 'Original Row Number']].rename(columns={
                        user_reg_col: 'Registration No', user_cgpa_col: 'User CGPA'
                    })

                    # --- MODIFICATION FOR CASE-INSENSITIVE COMPARISON ---
                    df_real_prep['Registration No'] = df_real_prep['Registration No'].astype(str).str.lower()
                    df_user_prep['Registration No'] = df_user_prep['Registration No'].astype(str).str.lower()

                    merged_df = pd.merge(df_user_prep, df_real_prep, on='Registration No', how='inner')

                    # --- CORRECTED & IMPROVED DISCREPANCY FINDING ---
                    # Use np.isclose for float comparison and filter directly (more efficient)
                    # The '~' symbol means 'not', so we find rows where the CGPAs are NOT close.
                    discrepancies = merged_df[~np.isclose(merged_df['User CGPA'], merged_df['Real CGPA'])]

                    if discrepancies.empty:
                        st.success("✅ **All Good!** No CGPA discrepancies were found between the two files.")
                    else:
                        st.error(f"🚨 Found {len(discrepancies)} discrepancies!")
                        display_df = discrepancies[[
                            'Original Row Number',
                            'Registration No',
                            'User CGPA',
                            'Real CGPA'
                        ]].rename(columns={'Original Row Number': "Row in User's File"})

                        st.dataframe(display_df.set_index("Row in User's File"), use_container_width=True)

                except Exception as e:
                    st.error(f"An error occurred during processing: {e}")
        else:
            st.warning("⚠️ Please upload both files before proceeding.")

if __name__ == "__main__":
    main()