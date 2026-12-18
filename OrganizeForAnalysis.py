#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 31 11:38:16 2025

@author: zugmana2

This code will reorganize the results of the previous script to get the needed variables.

Highest H-index amongst all authors
H index of first author
H index of corresponding authors

"""

import pandas as pd
import seaborn
import numpy as np

tabledata = pd.read_excel('/Users/zugmana2/Documents/JAACAP-edit/data/JAACAPTripleMaskedPilot_All Manuscripts_Cleaned_2025_0729.xlsx', header = 1)
# Transform names to lower case
tabledata["Corresponding Author"] = tabledata["Corresponding Author"].str.lower()
hindexbyauthor = pd.read_csv('/Users/zugmana2/Documents/JAACAP-edit/firstname_lastname_.csv',encoding='utf-8-sig')
# Transform all names to lower case
hindexbyauthor["AuthorLastName"] = hindexbyauthor["AuthorLastName"].str.lower()
hindexbyauthor["AuthorFirstName"] = hindexbyauthor["AuthorFirstName"].str.lower()
tabledata["higherH"] = np.nan
tabledata["firsth"] = np.nan
tabledata["correspondingh"] = np.nan
# Easier to do a for loop.
for idx,paper in tabledata.iterrows():
    # Get paper data
    paperh = hindexbyauthor.loc[hindexbyauthor["Identifier"] == paper["Response ID"]]
    # max value
    tabledata.loc[idx,"higherH"] = paperh["HValue"].max()
    # First Author
    if len(paperh) > 0:
        tabledata.loc[idx,"firsth"] = paperh.iloc[0]["HValue"]
    # And now corresponding... for that, let's first match the last name. If it doesn't work we match the first name too.
    if not isinstance(paper["Corresponding Author"], str):
        tabledata.loc[idx,"correspondingh"] = np.nan
        continue
    CorrespondingLast = paper["Corresponding Author"].split(" ")[-1] 
    paperh = paperh.loc[paperh["AuthorLastName"] == CorrespondingLast]
    if len(paperh) == 1:
        tabledata.loc[idx,"correspondingh"] = paperh.iloc[0]["HValue"]
    elif len(paperh) > 1:
        CorrespondingFirst = paper["Corresponding Author"].split(" ")[0] 
        paperh = paperh.loc[paperh["AuthorFirstName"] == CorrespondingFirst]
        if len(paperh) == 1:
            tabledata.loc[idx,"correspondingh"] = paperh.iloc[0]["HValue"]
        else : 
            print(f"Cannot Disanbiguate {CorrespondingFirst} {CorrespondingLast}")


tabledata.to_csv('/Users/zugmana2/Documents/JAACAP-edit/firstname_lastname_intable.csv',encoding='utf-8-sig' ,index=False)
