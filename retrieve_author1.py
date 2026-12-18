#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr 21 13:46:02 2025

@author: zugmana2
"""
import pandas as pd
import json
import requests
import urllib.parse
import pandas as pd
import re
import time
from pathlib import Path
import numpy as np
#Adapt this function to use in a dictionary.
# The two functions below are from clarivate's github
def analyze_core_papers(doc):
    """Get the JSON data from the API response, extracts the main metadata fields, and saves them
     to the papers list

    :param doc: dict.
    :return: dict.
    """
    times_cited = 0
    for database in doc['dynamic_data']['citation_related']['tc_list']['silo_tc']:
        if database['coll_id'] == 'WOS':
            times_cited = database['local_count']
            break
    return {'UT': doc['UID'], 'times_cited': times_cited, 'tc_minus_sc': times_cited}
#
def calculatehindex(listofpapers):
    # Calculate the standard H-index (which includes the self-citations).
    listofpapers.sort(reverse=True, key=lambda x: x['times_cited'])
    h_index_including_sc = len(listofpapers)
    for paper in listofpapers:
        if listofpapers.index(paper) + 1 > paper['times_cited']:
            h_index_including_sc = listofpapers.index(paper)
            break
    return h_index_including_sc

# Check if any of the documents are referencing any other documents from the initial search query.
def adjustcitation(listofpapers,HEADERS):
    for paper in listofpapers:
        print(f'Checking self-references in paper {listofpapers.index(paper) + 1} of {len(listofpapers)}')
        initial_response = requests.get(
            f"https://api.clarivate.com/api/wos/references?databaseId=WOS&uniqueId={paper['UT']}&"
            f"count=0&firstRecord=1",
            headers=HEADERS,
            timeout=16, verify = False)
        time.sleep(5)
        initial_cited_data = initial_response.json()
        total_records = initial_cited_data['QueryResult']['RecordsFound']
        requests_required = ((total_records - 1) // 100) + 1
        for i in range(requests_required):
            subsequent_cited_response = requests.get(
                f"https://api.clarivate.com/api/wos/references?databaseId=WOS&uniqueId={paper['UT']}&"
                f"count=100&firstRecord={i}01",
                headers=HEADERS,
                timeout=16, verify = False)
            time.sleep(5)
            data = subsequent_cited_response.json()
            for cited_reference in data['Data']:
                for cited_paper in listofpapers:
                    if cited_reference['UID'] == cited_paper['UT']:
                        cited_paper['tc_minus_sc'] -= 1
    adjustedh2 = calculateadjustedh(listofpapers)
    return listofpapers,adjustedh2

# Calculate the H-index without self-citations
def calculateadjustedh(listofpapers):
    listofpapers.sort(reverse=True, key=lambda x: x['tc_minus_sc'])
    h_index_excluding_sc = len(listofpapers)
    for paper in listofpapers:
        if listofpapers.index(paper) + 1 > paper['tc_minus_sc']:
            h_index_excluding_sc = listofpapers.index(paper)
            break
    return h_index_excluding_sc



def simplifystring(stringo,listofstrings):
    # chars = ''.join(map(re.escape, listofstrings))
    # return re.sub(f"[{chars}]","",stringo)
    for string in listofstrings:
        stringo = stringo.replace(string,'')
    return stringo

def invertnameorder(stringo):
    splitted = stringo.split(" ")
    # Step 2: Swap the first and last elements of the list
    if len(splitted) > 1:
        newname = [splitted[-1], splitted[0]]
    if len(splitted) > 2:
        middlenames = [x for x in splitted if x not in newname]
        print(middlenames)
        newname = newname +  middlenames 
   
    output_string = " ".join(newname)
    return output_string

def returnthequery(author):
    SEARCH_QUERY = f'AU=({author}) and WC=(PSYCHIATRY or PSYCHOLOGY)'
    #SEARCH_QUERY = f'AU=({author})'
    query = f"https://wos-api.clarivate.com/api/wos?databaseId=WOS&usrQuery={urllib.parse.quote(SEARCH_QUERY)}"
            
    return query.replace(" ","")

def querycrossref(authorfirstname,authorlastname,fields=None):
    names = urllib.parse.quote(f"{authorfirstname}+{authorlastname}")
    query=f"https://api.crossref.org/works?query.author={names}?filter=type:journal-article"
    if fields:
        fields = "+".join(fields)
        f = urllib.parse.quote(fields)
        query = query + f"?query.category-name={f}"
    return query
# Things to solve:  
# 1 -Accents and other non-standard characters work? - in theory using percent encoding should be safe. The problem might be with WOS search engine.. need to test.
# 2 -Remove nans.
# 3 - Clear commans.
# if not authors:
#     authors = {}

#%%
# This block will attempt to process the list of authors first, then create what is needed for submission instead of doing it all in one for-loop
# 

# Get author information and clear table for use.
df = pd.read_excel('/Users/zugmana2/Documents/JAACAP-edit/data/JAACAPTripleMaskedPilot_All Manuscripts_Cleaned_2025_0729.xlsx', header = 1)
# Let's try to consolidate all authors name in a single column, keeping the Response ID as identifier for the manuscript (Otherwise put in long format instead of wide).
authors = {}
authorcolumns = [c for c in df.columns if "Author" in c]
authorcolumns = [c for c in authorcolumns if not "Corresponding" in c]
df_name_all = pd.DataFrame()
for idx,row in df.iterrows():
    authorspaper =  row[authorcolumns]
    authorspaper.dropna(inplace=True)
    authorspaper = authorspaper.apply(lambda x : str(x).split(',')[0]) # Usually what is after a comma is not to be taken into account
    # Drop PhD and MD from names (they should've been removed... but just in case)
    list_toremove = ["PhD","Ph.","Ph.D.","M.D.","Ph.D","BA","BM","BS","/","MClinPsy","FCPsych","DClinPsy","MD","MMed",",","PharmD","MSc","MS","MPH","DO","LPC-S","Psychiatry", "Fellowship in CLP"]
    authorspaper = authorspaper.apply(lambda x : simplifystring(x,list_toremove))
    authorspaper.dropna(inplace=True)
    # Assume it is always First Middle Last
    splitnames = authorspaper.str.split(" ")
    splitnames = splitnames.apply(lambda x : [name for name in x if name != ""] ) # This removes empty characters
    # Initialize lists to hold the names
    first_names = []
    last_names = []
    middle_names = []
    
    # Loop through the series and extract the names
    for names in splitnames:
        if len(names) == 0:
            continue
        if len(names) >= 1:
            first_names.append(names[0])
        if len(names) > 1:
            last_names.append(names[-1])
        if len(names) > 2:
            middle_names.append(' '.join(names[1:-1]))
        else:
            middle_names.append('')
    
    # Create a DataFrame with the new variables
    df_name = pd.DataFrame({
        'FirstNames': first_names,
        'LastNames': last_names,
        'MiddleNames': middle_names,
        #'OriginalName': list(names),
        'Identifier': row["Response ID"]})
    df_name_all = pd.concat((df_name_all,df_name))
    #print(df_name)
#df_name_all.reset_index(inplace=True)
    

#%%
# Now for each author calculate h-index
# Search variations and recommendations can be found here https://webofscience.help.clarivate.com/en-us/Content/search-rules.html
# I'll try to follow the recomendations there, but predominantely I will do the following.
# Search using Only Last name + Initial (i.e.: Zugman A*)
# Search using First Name and Last Name in full (i.e.: Zugman Andre)
# Search using  First Name Initianls and Last Name (I don't have a middle name, but let's assume I have, Zugman, Andre L*) middle name initials will be followed by a wildcard
# In the cases where there is no middle name will skip for option 3, same if first name is only one letter.
# I'll leave non-english characters as they were in the table.

df_name_all.reset_index(inplace=True,drop=True)
APIKEY = "YOURKEYHERE"
HEADERS = {'X-APIKey': APIKEY}
WOS = True
CROSSREF = False

newdf = pd.DataFrame()
#%%
for idx,author in df_name_all.iterrows():
    # Sometimes the connection fails for no clear reason. This is to skip previously retrieved info.
    if idx in list(newdf.index):
        continue
    print(f"working on author # {idx}: {author['LastNames']}, {author['FirstNames']}")
    # First option
    Initial = author['FirstNames']
    LastName = author['LastNames']
   
    if WOS :
        searchname = f"{LastName}, {Initial}"
        query = returnthequery(searchname)
        print(query)
        initial_response = requests.get(query + "&count=0",
            headers=HEADERS,
            timeout=32, verify = False
        )
        time.sleep(1)
        data = initial_response.json()
        QueryID = data["QueryResult"]["QueryID"]
        query2 =  f"https://wos-api.clarivate.com/api/wos/citation-report/{QueryID}"
        follow_upresponse = requests.get(query2,
            headers=HEADERS,
            timeout=48, verify = False
        )
        time.sleep(4)
        if follow_upresponse.ok :
            data2 = follow_upresponse.json()[0]
            years = data2.pop('CitingYears')
            data2_df = pd.DataFrame(data2,index=[idx])
            data2_df["AuthorFirstNameSearched"] =  Initial
            data2_df["AuthorLastNameSearched"]  =  LastName
            data2_df["AuthorFirstName"]         =  author['FirstNames']
            data2_df["AuthorLastName"]          =  author['LastNames']
            data2_df["Identifier"]              =  author["Identifier"]
            data2_df["Query"]                   =  query
            data2_df["QueryNumber"]             =  QueryID
            data2_df["RecordsFound"]             =  data["QueryResult"]['RecordsFound']
            newdf = pd.concat([newdf,data2_df])
        else :
            data2_df_fail = {}
            for key in newdf.columns:
                data2_df_fail[key] = {}
            data2_df_fail["AuthorFirstNameSearched"] =  Initial
            data2_df_fail["AuthorLastNameSearched"]  =  LastName
            data2_df_fail["AuthorFirstName"]         =  author['FirstNames']
            data2_df_fail["AuthorLastName"]          =  author['LastNames']
            data2_df_fail["Identifier"]              =  author["Identifier"]
            data2_df_fail["Query"]                   =  query
            data2_df_fail["QueryNumber"]             =  QueryID
            data2_df_fail["HValue"]                  =  0
            data2_df_fail["RecordsFound"]            =  0
            data2_df = pd.DataFrame(data2_df_fail,index=[idx])
            newdf = pd.concat([newdf,data2_df])
        #merged_df = pd.merge(df1, df2, left_index=True, right_index=True, how='inner')
        #total_records = data['QueryResult']['RecordsFound']
        #print(f"Total Records Found = {total_records}")
        #requests_required = ((total_records - 1) // 100) + 1
        #papersdict = {}
        #papersanalyzed = []
        #papers = []
        #for i in range(requests_required):
        #    papersdict[i] = {}
        #    subsequent_response = requests.get(
        #        query + f'&count=100&firstRecord={i}01',
        #        headers=HEADERS,
        #        timeout=16, verify = False
        #    )
        #    time.sleep(5)
        #    papersdict[i]["query"] = query + f'count=100&firstRecord={i}01'
        #    data = subsequent_response.json()
        #    papersdict[i]["data"] = data
        #    for wos_record in data['Data']['Records']['records']['REC']:
        #        papersanalyzed.append(analyze_core_papers(wos_record))
        #        papers.append(wos_record)
        #hindex = calculatehindex(papersanalyzed)
        #print(hindex)
    #elif CROSSREF :
    #    query = querycrossref(author['FirstNames'],author['LastNames'],fields=["PYCHIATRY","PSYCHOLOGY"])
    #    print(query)
    #    print("Not fully implemented yet.")
    #    initial_response = requests.get(query, verify=False)
    
# Save new df
newdf.to_csv('/Users/zugmana2/Documents/JAACAP-edit/firstname_lastname_.csv',encoding='utf-8-sig')    
    
#%%
# Groupby and save the average
newdf["HValue"] = newdf["HValue"].astype(int)
meandf = newdf.groupby("Identifier")["HValue"].mean()
meandf.to_csv('/Users/zugmana2/Documents/JAACAP-edit/firstname_lastname_average.csv')



