# to skip unneccesary warnings
import warnings
warnings.filterwarnings("ignore", category=Warning)

import pandas as pd
import numpy as np
import torch
import os

from tqdm import tqdm #progress bar

import json
import re

import openai
import time
from openai import OpenAI
from sklearn.metrics import confusion_matrix

##### Start of Coding #####
file_name=r"C:\Users\kuber\Documents\WOrk\2025-05\Project\canine_Abdomen_Kuber_LLM.xlsx" # file needed for LLM to read Conclusion and findings and then output the classification result.
api_file_name=r"C:\Users\kuber\Documents\WOrk\2025-05\Project\chatgpt_config.json" #Api Key file
Prompt=r"C:\Users\kuber\Documents\WOrk\2025-05\Project\Canine_Abdomen_Prompt.txt" #Prompt for LLM run
LLM_output=r"C:\Users\kuber\Documents\WOrk\2025-05\Project\canine_abdomen_Kuber_Scoring_LLM_OP.xlsx" #file name to store the LLm output
manully_scored_file=r"C:\Users\kuber\Documents\WOrk\2025-05\Project\canine_Abdomen_Kuber_Scoring.xlsx" #manually scored case file
confusion_matrix_ouput_filename=r"C:\Users\kuber\Documents\WOrk\2025-05\Project\canine_abdomen_cm.xlsx" #Select the path and name of file where you want to store the Confusion matric output

#Reading the file data into a Dataframe
df = pd.read_excel(file_name)

#Creating a list of conditions provided in the Excel file
df_condition=df.drop(columns={'CaseID','Link to AI report','Link to Rad report','Findings (original radiologist report)','Conclusions (original radiologist report)'})
condition_list=df_condition.columns.tolist()

# Define a function to read a JSON config file and return its contents as a dictionary.
def read_config(config_file):
  """Reads a JSON config file and returns a dictionary."""
  with open(config_file, 'r') as f:
    return json.load(f)

#loading ChatGPT api keys
config = read_config(api_file_name)  #Copy and paste the path of the config file uploaded in Colab
api_key = config.get("discover")
openai_client = openai.OpenAI(api_key=api_key)

#Cleaning up the Dataframe to keep columns needed for LLM run
df_cleaned = df.rename(columns={"Findings (original radiologist report)":"Findings","Conclusions (original radiologist report)":"Conclusions"})
df_cleaned = df_cleaned.drop(columns=['Link to AI report','Link to Rad report'])
df_cleaned["Status"]=""

#System Prompt
System_Prompt="""You are a board certified radiologist and assigned with classifying canine condition as "Normal" or "Abnormal" for findings provided"""


with open(Prompt, "r", encoding="utf-8") as f:
    prompt_template = f.read().strip()

#Starting with LLM run by calling gpt-4o-mini and 200 tokens
for index,row in df_cleaned.iterrows():
  findings=row['Findings']
  conclusion=row['Conclusions']
  if row["Status"] == 'Complete':
    continue
  Prompt=f''' {prompt_template} Findings:{findings}, Conclusion{conclusion}'''

  llm_output = openai_client.chat.completions.create(
              model="gpt-4o-mini",
              messages=[
                  {"role": "system", "content": System_Prompt},
                  {"role": "user", "content": Prompt}
              ],
              temperature=0,
              max_tokens=200
          )
  print(llm_output.choices[0].message.content) #to check the output format, if LLm isnt halucinating

  df_cleaned["Status"] = df_cleaned["Status"].astype("object")
  df_cleaned.at[index, "llm_output"] = llm_output.choices[0].message.content
  df_cleaned.at[index, "Status"] = 'Complete'

  output_parts = llm_output.choices[0].message.content.split('|')

  for i, condition in enumerate(condition_list):
      try:
          df_cleaned.at[index, condition] = output_parts[i * 2 + 1].strip()
      except IndexError:
          df_cleaned.at[index, condition] = "Unknown"


# output LLM run data to below file to validate the results rename the file name as per requirement
df_cleaned.to_excel(LLM_output, index=False)

#Input Manually marked Cases to create a confusion matrix
ground_truth = pd.read_excel(manully_scored_file)
# llmoutput = pd.read_excel(r"C:\Users\kuber\Documents\WOrk\2025-05\Project\canine_abdomen_Kuber_Scoring_LLM_OP.xlsx")

#### Confusion Matrix #####
Confusion_matrix_df = ground_truth.merge(df_cleaned, how="inner", on ="CaseID", suffixes=('_manual','_pred'))
# Confusion_matrix_df = ground_truth.merge(llmoutput, how="inner", on ="CaseID", suffixes=('_manual','_pred'))

Confusion_matrix_df.drop(columns={"Link to AI report","Link to Rad report","Findings (original radiologist report)","Conclusions (original radiologist report)",
                                  "Recommendations (original radiologist report)","Original Radiologist","Findings (AI report)","Conclusions (AI report)","Recommendations (AI report)"
                                  ,"llm_output","Status"}, inplace=True)


#rearranging columns
col_to_move = ['Findings','Conclusions']
start_position=1

moved_col=Confusion_matrix_df[col_to_move]
Confusion_matrix_df=Confusion_matrix_df.drop(columns=col_to_move)

for i , col_name in enumerate(col_to_move):
  Confusion_matrix_df.insert(start_position + i, col_name, moved_col[col_name])


final_list=[]

for cond in condition_list:
  y_true=Confusion_matrix_df[f"{cond}_manual"]
  y_pred=Confusion_matrix_df[f"{cond}_pred"]

  y_true = [str(label) for label in y_true]
  y_pred = [str(pred) for pred in y_pred]

  cm=confusion_matrix(y_true,y_pred,labels=["Normal","Abnormal"])

  tn, fp, fn, tp = cm.ravel()

  sensitivity = tp / (tp + fn) * 100 if (tp + fn) > 0 else 0
  specificity = tn / (tn + fp) * 100 if (tn + fp) > 0 else 0

  final_list.append(
      {
          "conditions":cond,
          "tp_positive":tp,
          "fn_positive":fn,
          "tn_positive":tn,
          "fp_positive":fp,
          "sensitivity":f"{sensitivity:.2F}%",
          "specificity":f"{specificity:.2F}%"
      }
  )

final_df=pd.DataFrame(final_list)
final_df.head()

final_df.to_excel(confusion_matrix_ouput_filename, index=False)
