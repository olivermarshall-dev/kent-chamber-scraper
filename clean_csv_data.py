import csv
import pandas as pd

def clean_and_deduplicate_csv(input_file, output_file):
    """Clean and deduplicate the CSV data"""
    
    # Read the CSV file
    df = pd.read_csv(input_file)
    
    print(f"Original data: {len(df)} rows")
    
    # Remove rows where Company Name is "Find out More" or similar
    df = df[~df['Company Name'].str.contains('Find out More', case=False, na=False)]
    print(f"After removing 'Find out More': {len(df)} rows")
    
    # Remove exact duplicates
    df = df.drop_duplicates()
    print(f"After removing exact duplicates: {len(df)} rows")
    
    # Remove duplicates based on Company Name and Email (keeping first occurrence)
    df = df.drop_duplicates(subset=['Company Name', 'Email'], keep='first')
    print(f"After removing duplicates by Company Name and Email: {len(df)} rows")
    
    # Sort by Company Name for better organization
    df = df.sort_values('Company Name')
    
    # Save cleaned data
    df.to_csv(output_file, index=False)
    print(f"\nCleaned data saved to {output_file}")
    
    return df

if __name__ == "__main__":
    # Clean the partial directory data
    cleaned_df = clean_and_deduplicate_csv(
        'kent_partial_directory.csv',
        'kent_cleaned_directory.csv'
    )
    
    # Display some statistics
    print("\nData Summary:")
    print(f"Total unique businesses: {len(cleaned_df)}")
    print(f"Businesses with email: {cleaned_df['Email'].notna().sum()}")
    print(f"Businesses with phone: {cleaned_df['Phone'].notna().sum()}")
    print(f"Businesses with website: {cleaned_df['Website'].notna().sum()}")