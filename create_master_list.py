import pandas as pd
import os
from datetime import datetime

def create_master_list():
    """Combine all CSV files into one Master List with deduplication"""
    
    print("🔄 Creating Master List from all CSV files...")
    print("="*60)
    
    # Find all relevant CSV files
    csv_files = []
    
    # Add the original cleaned directory
    if os.path.exists('kent_cleaned_directory.csv'):
        csv_files.append('kent_cleaned_directory.csv')
        print(f"✓ Found: kent_cleaned_directory.csv")
    
    # Add all progress files
    progress_files = [f for f in os.listdir('.') if f.startswith('kent_progress_') and f.endswith('.csv')]
    for file in sorted(progress_files):
        csv_files.append(file)
        print(f"✓ Found: {file}")
    
    # Add any other kent CSV files (backup/emergency files)
    other_files = [f for f in os.listdir('.') if f.startswith('kent_') and f.endswith('.csv') 
                   and 'progress' not in f and 'cleaned_directory' not in f and 'master' not in f.lower()]
    for file in other_files:
        csv_files.append(file)
        print(f"✓ Found: {file}")
    
    if not csv_files:
        print("❌ No CSV files found to combine!")
        return
    
    print(f"\n📊 Total files to combine: {len(csv_files)}")
    
    # Load and combine all data
    all_dataframes = []
    total_rows = 0
    
    for file in csv_files:
        try:
            df = pd.read_csv(file)
            print(f"  📄 {file}: {len(df)} businesses")
            all_dataframes.append(df)
            total_rows += len(df)
        except Exception as e:
            print(f"  ⚠️  Error reading {file}: {e}")
            continue
    
    if not all_dataframes:
        print("❌ No valid CSV files could be loaded!")
        return
    
    print(f"\n🔄 Combining {total_rows} total rows...")
    
    # Combine all dataframes
    master_df = pd.concat(all_dataframes, ignore_index=True)
    print(f"✓ Combined: {len(master_df)} total rows")
    
    # Deduplicate based on Company Name and Email
    print(f"\n🔍 Removing duplicates...")
    before_dedup = len(master_df)
    
    # Remove rows with empty emails first
    master_df = master_df[master_df['Email'].notna() & (master_df['Email'].str.strip() != '')]
    print(f"  • Removed rows with empty emails: {before_dedup - len(master_df)} rows")
    
    # Remove duplicates based on Email (most reliable unique identifier)
    master_df = master_df.drop_duplicates(subset=['Email'], keep='first')
    after_dedup = len(master_df)
    print(f"  • Removed email duplicates: {before_dedup - after_dedup} rows")
    
    # Sort by Company Name for better organization
    master_df = master_df.sort_values('Company Name', na_position='last')
    print(f"✓ Sorted by Company Name")
    
    # Ensure all expected columns exist
    expected_columns = ['Company Name', 'Address', 'Phone', 'Email', 'Website']
    for col in expected_columns:
        if col not in master_df.columns:
            master_df[col] = ''
            print(f"  • Added missing column: {col}")
    
    # Reorder columns to standard format
    master_df = master_df[expected_columns]
    
    # Clean up any remaining data issues without altering content
    master_df = master_df.fillna('')  # Replace NaN with empty strings
    
    # Save the Master List
    filename = 'Master List.csv'
    master_df.to_csv(filename, index=False, encoding='utf-8')
    
    # Print final statistics
    print(f"\n🎉 MASTER LIST CREATED SUCCESSFULLY!")
    print("="*60)
    print(f"📊 Final Statistics:")
    print(f"  • Total businesses: {len(master_df)}")
    print(f"  • Businesses with phone: {(master_df['Phone'] != '').sum()}")
    print(f"  • Businesses with email: {(master_df['Email'] != '').sum()}")
    print(f"  • Businesses with website: {(master_df['Website'] != '').sum()}")
    print(f"  • Businesses with address: {(master_df['Address'] != '').sum()}")
    print(f"\n💾 Saved as: {filename}")
    print(f"⏰ Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Show sample of data
    print(f"\n📋 Sample of Master List (first 5 businesses):")
    print("-" * 60)
    for i in range(min(5, len(master_df))):
        row = master_df.iloc[i]
        print(f"{i+1}. {row['Company Name']}")
        print(f"   📧 {row['Email']}")
        print(f"   📞 {row['Phone']}")
        print()
    
    return master_df

if __name__ == "__main__":
    create_master_list()