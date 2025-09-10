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
    Normalizes both the column name and aliases for a robust match.
    """
    for col in df.columns:
        # Normalize by making lowercase and removing spaces/underscores
        normalized_col = col.lower().replace(" ", "").replace("_", "")
        if normalized_col in aliases:
            return col
    return None

def main():
    st.set_page_config(page_title="CGPA & Name Discrepancy Checker", layout="wide")
    st.title("🎓 CGPA & Name Discrepancy Checker")
    st.markdown("""
    Upload two files (**Excel or CSV**) to compare student data. This tool will:
    1.  Filter the Master sheet for students with registration numbers starting with **2022**.
    2.  Compare students based on their **Name** and **CGPA**.
    3.  Isolate students with duplicate names for manual checking.
    """)

    # --- UPDATED ALIASES ---
    REG_NO_ALIASES = ['regno', 'regno.', 'registrationnumber', 'regnno', 'registrationno', 'registrationno.']
    CGPA_ALIASES = ['cgpa', 'cg', 'cumulativegrade', 'cumulativegradepointaverage']
    NAME_ALIASES = ['name', 'studentname', 'fullname', 'student', 'candidate_name']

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

                    # Add original row numbers to user's df to help them find the data
                    df_user['Original Row Number'] = df_user.index + 2

                    # --- FIND ALL REQUIRED COLUMNS ---
                    real_reg_col = find_column_name(df_real, REG_NO_ALIASES)
                    real_name_col = find_column_name(df_real, NAME_ALIASES)
                    real_cgpa_col = find_column_name(df_real, CGPA_ALIASES)
                    
                    user_name_col = find_column_name(df_user, NAME_ALIASES)
                    user_cgpa_col = find_column_name(df_user, CGPA_ALIASES)

                    # --- VALIDATE THAT ALL COLUMNS WERE FOUND ---
                    if not all([real_reg_col, real_name_col, real_cgpa_col, user_name_col, user_cgpa_col]):
                        st.error("Error: Could not automatically detect required columns (Registration No, Name, CGPA) in one or both files.")
                        # Help user debug by showing which columns were found
                        st.info(f"""
                        **Column Detection Status:**
                        - Master File Reg No: `{'Found' if real_reg_col else 'Not Found'}`
                        - Master File Name: `{'Found' if real_name_col else 'Not Found'}`
                        - Master File CGPA: `{'Found' if real_cgpa_col else 'Not Found'}`
                        - User File Name: `{'Found' if user_name_col else 'Not Found'}`
                        - User File CGPA: `{'Found' if user_cgpa_col else 'Not Found'}`
                        """)
                        return

                    # --- 1. FILTER MASTER DATA FOR REG NO STARTING WITH '2022' ---
                    # Use .copy() to avoid SettingWithCopyWarning
                    df_real[real_reg_col] = df_real[real_reg_col].astype(str)
                    df_real_filtered = df_real[df_real[real_reg_col].str.startswith('2022')].copy()

                    if df_real_filtered.empty:
                        st.warning("The Master file contains no students with a Registration Number starting with '2022'.")
                        return
                    
                    # --- 2. HANDLE DUPLICATE NAMES ---
                    # Normalize names for duplicate checking
                    df_real_filtered['normalized_name'] = df_real_filtered[real_name_col].astype(str).str.lower().str.strip()
                    df_user['normalized_name'] = df_user[user_name_col].astype(str).str.lower().str.strip()

                    # Find names that are duplicated within each file
                    real_dup_names = set(df_real_filtered[df_real_filtered.duplicated(subset=['normalized_name'], keep=False)]['normalized_name'])
                    user_dup_names = set(df_user[df_user.duplicated(subset=['normalized_name'], keep=False)]['normalized_name'])
                    
                    # Combine all names that are duplicates in either file
                    all_duplicate_names = sorted(list(real_dup_names | user_dup_names))

                    if all_duplicate_names:
                        st.warning("⚠️ **Duplicate Names Found**")
                        st.markdown("The following names appear multiple times in the files. They have been **excluded** from the automatic check and should be verified manually.")
                        
                        # Create a clean dataframe of all records with duplicate names for manual review
                        manual_check_real_df = df_real_filtered[df_real_filtered['normalized_name'].isin(all_duplicate_names)]
                        manual_check_user_df = df_user[df_user['normalized_name'].isin(all_duplicate_names)]
                        
                        st.write("**Records from Master File:**")
                        st.dataframe(manual_check_real_df[[real_name_col, real_reg_col, real_cgpa_col]], use_container_width=True)
                        st.write("**Records from User File:**")
                        st.dataframe(manual_check_user_df[['Original Row Number', user_name_col, user_cgpa_col]].set_index('Original Row Number'), use_container_width=True)

                    # Create new dataframes for comparison by *excluding* the duplicates
                    df_real_unique = df_real_filtered[~df_real_filtered['normalized_name'].isin(all_duplicate_names)]
                    df_user_unique = df_user[~df_user['normalized_name'].isin(all_duplicate_names)]

                    # --- 3. PREPARE DATAFRAMES FOR MERGING (using unique-name data) ---
                    df_real_prep = df_real_unique[[real_name_col, real_cgpa_col, 'normalized_name']].rename(columns={
                        real_name_col: 'Name', real_cgpa_col: 'Real CGPA'
                    })
                    df_user_prep = df_user_unique[[user_name_col, user_cgpa_col, 'Original Row Number', 'normalized_name']].rename(columns={
                        user_name_col: 'Name', user_cgpa_col: 'User CGPA'
                    })

                    # Merge based on the normalized name
                    merged_df = pd.merge(df_user_prep, df_real_prep, on='normalized_name', how='inner')

                    # --- FIND DISCREPANCIES USING NUMPY FOR SAFE FLOAT COMPARISON ---
                    # The '~' negates the condition, finding rows where CGPAs are NOT close.
                    discrepancies = merged_df[~np.isclose(merged_df['User CGPA'], merged_df['Real CGPA'])]

                    st.markdown("---")
                    if discrepancies.empty:
                        st.success("✅ **All Good!** No CGPA discrepancies were found for students with unique names.")
                    else:
                        st.error(f"🚨 **Found {len(discrepancies)} discrepancies for students with unique names!**")
                        display_df = discrepancies[[
                            'Original Row Number',
                            'Name_x',  # Name from the user's file
                            'User CGPA',
                            'Real CGPA'
                        ]].rename(columns={
                            'Original Row Number': "Row in User's File",
                            'Name_x': 'Student Name'
                        })
                        st.dataframe(display_df.set_index("Row in User's File"), use_container_width=True)

                except Exception as e:
                    st.error(f"An unexpected error occurred during processing: {e}")
        else:
            st.warning("⚠️ Please upload both files to proceed.")

if __name__ == "__main__":
    main()