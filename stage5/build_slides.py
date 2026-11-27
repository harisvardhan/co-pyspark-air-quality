from pathlib import Path
import json
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
S=Path(__file__).resolve().parent;R=S.parent
b=json.loads((R/'stage3/runs/baseline_v1/results.json').read_text());t=json.loads((R/'stage4/runs/controlled_v1/final_results.json').read_text())
P=Presentation();P.slide_width=Inches(13.333);P.slide_height=Inches(7.5)
NAVY='123342';TEAL='087E8B';INK='243F4B';GRAY='5D727C';WHITE='FFFFFF';PALE='EDF4F6';ORANGE='B86B26'
script=[];spec=[]
def text(sl,x,y,w,h,txt,size=22,color=INK,bold=False):
 box=sl.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=box.text_frame;tf.word_wrap=True
 for i,line in enumerate(txt.split('\n')):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Aptos';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(color);p.space_after=Pt(10)
 return box

def rect(sl,x,y,w,h,color):
 sh=sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(color);sh.line.fill.background();return sh

def slide(title,notes,source='Project evidence',dark=False):
 s=P.slides.add_slide(P.slide_layouts[6]);idx=len(P.slides)
 rect(s,0,0,13.333,7.5,NAVY if dark else WHITE)
 if not dark:
  rect(s,0,0,13.333,.16,TEAL);text(s,.55,.35,12.2,.85,title,29,NAVY,True)
  rect(s,.58,1.25,12.1,.025,'B7CDD4')
 text(s,.58,7.08,11.4,.25,source,10,'ABC8D2' if dark else GRAY)
 text(s,12.25,7.02,.6,.35,f'{idx:02d}',12,'ABC8D2' if dark else GRAY)
 s.notes_slide.notes_text_frame.text=notes
 script.append(f'## Slide {idx}: {title}\n\n{notes}\n')
 spec.append({'slide':idx,'title':title,'source':source,'notes':notes})
 return s

def bullets(s,items,x=.7,y=1.65,w=11.8,size=23):
 for i,item in enumerate(items):text(s,x,y+i*.95,w,.85,'• '+item,size)

def table(s,headers,rows,x=.65,y=1.7,w=12.0,h=3.6):
 sh=s.shapes.add_table(len(rows)+1,len(headers),Inches(x),Inches(y),Inches(w),Inches(h));tb=sh.table
 for i,row in enumerate([headers]+rows):
  for j,value in enumerate(row):
   c=tb.cell(i,j);c.text=str(value);c.fill.solid();c.fill.fore_color.rgb=RGBColor.from_string(NAVY if i==0 else (PALE if i%2 else WHITE));c.margin_left=Inches(.09);c.margin_right=Inches(.08)
   for p in c.text_frame.paragraphs:p.font.size=Pt(17 if len(headers)<6 else 15);p.font.name='Aptos';p.font.color.rgb=RGBColor.from_string(WHITE if i==0 else INK);p.font.bold=i==0
 return tb

s=slide('Project overview','Introduce the project as a reproducible evaluation and controlled optimization study. The prediction target is same-time reference carbon monoxide, not a future concentration. The main result is that GBT improved relative to its own frozen baselines, while validation-selected ridge regression worsened on the test sets. State that all metrics come from preserved experimental artifacts and that no models were retrained during final verification.','Academic project • Stages 1–5 • Review copy',True)
text(s,.75,.65,11.8,.45,'DATA SCIENCE & CLUSTER COMPUTING',17,'9BD4DB',True)
text(s,.75,1.5,11.8,2.1,'Performance Evaluation and Optimization\nof Air Quality Prediction Models\nUsing Apache PySpark',34,WHITE,True)
text(s,.78,4.1,11.5,.9,'Reproducible baselines • Controlled model selection\nHonest positive and negative results',23,'C3E1E6')
text(s,.78,5.65,11.5,1.0,'[Student name]  |  [Roll number]\n[Institution]  •  [Course]  •  [Supervisor]',17,WHITE)

s=slide('Research paper and reproducibility gap','Identify Ashraf and Moradiya’s 2025 KNIME study and the verified best reported result, GBT with Hour at R² 0.921. The study motivates six model variants, but does not disclose its complete feature matrix, retained row count, partition mechanism or learner settings. Explain that our project is a transparent approximation, not an exact recreation of the original KNIME state.','[1] Ashraf & Moradiya (2025), DOI 10.67065/f1nggh35')
bullets(s,['Selected paper: Ashraf & Moradiya (2025), UCI Air Quality','Paper best: GBT + Hour, reported R² = 0.921','Unknown: exact predictors, cleaning scope, split and hyperparameters','Our contribution: explicit assumptions + preserved, auditable experiments'])

s=slide('Official dataset: raw export versus usable observations','Describe the original UCI source, not a modified Kaggle copy. The raw CSV shape includes empty export artifacts. There are 9,357 actual hourly observations, and the proposed complete-case cohort has 6,941. Explain that CO(GT) is a reference-analyzer concentration in milligrams per cubic metre, while PT08.S1(CO) is a separate sensor response. The one-row discrepancy with UCI metadata remains documented.','[2] UCI Air Quality, DOI 10.24432/C59K5F; Stage 2 manifest')
table(s,['Audit item','Verified result'],[['Raw CSV','9,471 rows × 17 columns'],['Empty export artifacts','114 rows + 2 columns'],['Hourly observations','9,357; 10 Mar 2004–4 Apr 2005'],['Valid CO targets / modeling cohort','7,674 / 6,941'],['Target','CO(GT), mg/m³']],h=4.1)
text(s,.75,6.15,11.8,.5,'UCI metadata say 9,358 instances; no synthetic row was added.',18,GRAY)

s=slide('Preprocessing and feature contract','Explain semicolon parsing, decimal commas and the minus-200 missing-value sentinel. Rows missing the target or selected predictors are deleted under a provisional complete-case rule. NMHC is excluded because about 90 percent is missing. The eleven predictors are chemical sensor responses, reference pollutants and weather; Hour is added only to three variants. MinMax scaling is fitted on training data and never on the full dataset.','Stage 2 audit; config/baseline_protocol.json')
bullets(s,['Parse “;” separators, decimal commas and Date/Time explicitly','Replace −200 with null; complete-case deletion; no imputation','11 provisional predictors; append Hour for LR, RF and GBT variants','Fit MinMaxScaler on training only; target remains in mg/m³'])
text(s,.85,5.8,11.5,.65,'CO(GT), row IDs and split flags never enter the feature vector.',21,TEAL,True)

s=slide('PySpark architecture on a 12 GB laptop','Trace the Python driver through Py4J into Spark’s JVM execution. DataFrames and ML pipelines are the central abstractions. The verified setup uses Spark 4.0.1, Python 3.12 and Java 21, with local two-thread execution and a two-gibibyte JVM heap. Stress that local[2] is one machine, not two cluster nodes. This demonstrates distributed-compatible programming concepts but supplies no empirical cluster scalability result.','[8–10] Spark architecture and versioned documentation; environment.json')
s.shapes.add_picture(str(S/'figures/architecture.png'),Inches(.55),Inches(1.55),width=Inches(12.2))

s=slide('Four model families, six supported experiments','Briefly distinguish the models: linear regression fits a global additive relation; a tree partitions feature space; random forest averages randomized trees; boosting adds trees sequentially to reduce the current loss. The paper supports six variants because Hour is added to LR, RF and GBT. There is no GBT-without-Hour result here, so we cannot isolate an Hour effect for boosting.','[4–7,10] Algorithm foundations; verified paper experiment list')
table(s,['Family','Core idea','Stage 3 variants'],[['Linear regression','ŷ = β₀ + xᵀβ','Without Hour; with Hour'],['Decision tree','Recursive threshold splits','Without Hour'],['Random forest','Average randomized trees','Without Hour; with Hour'],['Gradient boosting','Sequential residual/loss fitting','With Hour']],h=3.8)
text(s,.75,6.0,11.7,.65,'Fixed provisional settings; full parameter maps saved with each fitted model.',19,GRAY)

s=slide('Experimental design: freeze, validate, then test','Explain that all outer splits have 5,552 training and 1,389 test rows and are read from disk rather than redrawn. Random-split tuning uses 4,441 inner-training and 1,111 validation rows. Chronological tuning uses two expanding windows, with validation strictly after training. All four choices were locked before any Stage 4 test evaluation. Nevertheless, Stage 3 test results had already been seen, so this is not a completely blind evaluation.','Frozen membership files; Stage 4 selection_lock.json and events.jsonl')
bullets(s,['Outer membership is unchanged: 5,552 train / 1,389 test','Random inner holdout: 4,441 / 1,111; deterministic ID hashing','Chronological folds: 3,331 → 1,110 and 4,441 → 1,111','All selections locked before final tests; prior test exposure disclosed'],size=22)

s=slide('Baseline results: LR + Hour leads both policies','Read the main observed baseline ranking: LR with Hour has the highest R² in both policies. The random score is 0.922116 and the chronological score is 0.886866. The comparison is descriptive and uses different test rows for the two policies. The paper’s negative tree and forest scores were not reproduced; missing original settings prevent diagnosing why. Do not describe the numerical LR score as beating the paper.','Stage 3 results.json; all scores measured on frozen held-out sets')
s.shapes.add_picture(str(S/'figures/baseline_r2.png'),Inches(.65),Inches(1.6),width=Inches(12.0))
text(s,.8,6.6,11.8,.35,'Best baseline: LR + Hour — random R² 0.922116; chronological R² 0.886866.',17,TEAL,True)

s=slide('Controlled tuning: a bounded, predeclared search','Explain the small search budget: eight GBT configurations, six linear configurations and unchanged controls. The search changes only hyperparameters; features, cleaning, outer memberships and preprocessing policy remain fixed. Candidate selection minimizes pooled validation RMSE within each family and policy. There are 42 validation fits and four final fits. This is not an enormous grid, and it does not tune against the outer test scores.','stage4/config.json; candidate_results.csv; no new feature-engineering arm')
table(s,['Family','Parameters examined','Budget'],[['GBT + Hour','Depth, rounds, step size, bins, minimum leaf','8 configurations'],['LR + Hour','Ridge strength and one elastic-net mixture','6 configurations'],['Selection','Lowest training-only validation RMSE','42 validation fits'],['Final assessment','Refit selected model on full outer training','4 selected fits']],h=3.7)
text(s,.75,5.9,11.8,.7,'Complete run: 438.5 s • local[2] • 2 GiB JVM heap • sequential fits',21,TEAL,True)

s=slide('Optimization outcomes: GBT gains, ridge worsens','Emphasize the matched comparison with each model’s own Stage 3 baseline. Random GBT RMSE decreases by 6.25 percent and chronological GBT by 2.38 percent. The selected ridge model increases test RMSE by 3.32 and 1.43 percent, respectively. Those negative outcomes are retained; no test-driven replacement was made. Neither the gains nor the regressions are claimed statistically significant.','Stage 4 final_results.json; lower RMSE is better')
s.shapes.add_picture(str(S/'figures/matched_test_rmse.png'),Inches(.65),Inches(1.55),width=Inches(12.0))
text(s,.75,6.65,11.8,.3,'GBT: −6.25% / −2.38% RMSE     Ridge LR: +3.32% / +1.43% RMSE',17,TEAL,True)

s=slide('Paper comparison: contextual, not a controlled contest','Present only verified reported metrics. The paper’s GBT R² is 0.921 with RMSE 0.407. Our tuned random GBT has R² 0.919356 and RMSE 0.400524. Different target variances can produce a lower RMSE but a lower R² across studies. Because exact rows, predictors, filtering and settings are unknown, there is no direct superiority claim. Chronological diagnostics are not compared against the paper’s unknown partition.','[1] Paper section 5.1; Stage 3 and Stage 4 saved results')
table(s,['GBT + Hour','R²','RMSE','Interpretation'],[['Paper reported','0.921','0.407','Original split/settings partly unknown'],['Project Stage 3 random','0.908249','0.427217','Provisional approximation'],['Project Stage 4 random','0.919356','0.400524','Matched improvement over own baseline']],h=3.1)
text(s,.8,5.35,11.7,.95,'No claim that the paper has been beaten.\nPaper MSE is NOT REPORTED.',24,TEAL,True)

s=slide('Random versus chronological: different diagnostics','Distinguish a randomly mixed same-time estimation task from estimation in a later period. Chronological GBT improves against its own baseline, but remains below the corresponding random R². This is consistent with a harder or shifted evaluation distribution, but does not prove sensor drift caused the difference. Both protocols still use same-time inputs: chronological splitting alone does not turn the task into future forecasting.','Separate policy-specific results; no pooled headline score')
table(s,['Selected model','Random R² / RMSE','Chronological R² / RMSE'],[['GBT + Hour','0.919356 / 0.400524','0.843091 / 0.518120'],['Ridge LR + Hour','0.916863 / 0.406668','0.883619 / 0.446219']],h=2.3)
bullets(s,['Temporal dependence and changing distributions remain plausible explanations','No future label or forecast horizon was constructed'],y=4.5,size=22)

s=slide('Limitations and scientific interpretation','List the main limits plainly. Complete-case selection can change the population. Same-time reference NOx, NO2 and benzene require operational availability. The original paper’s settings remain provisional. Tests have been inspected before, and one seed with few validation windows does not establish significance. Finally, local[2] demonstrates a programming architecture rather than cluster speedup or fault tolerance. These limitations constrain the scope of every conclusion.','Methodology and verification records; hypotheses are not measured causes')
bullets(s,['Same-time estimation; reference-analyzer inputs constrain deployment','Previously inspected tests; one seed; no significance analysis','Exact paper replication blocked by missing methodological details','One machine: no demonstrated cluster scalability or speedup'],size=22)

s=slide('Conclusion and defensible future work','Summarize the contribution as an evidence chain: official source, deterministic preparation, frozen splits, training-only pipelines, bounded validation and preserved results. GBT has observed matched gains, while ridge does not generalize its validation advantage to these test sets. Future work could obtain the KNIME workflow, test sensor-only inputs on a common cohort, reserve new temporal test data and benchmark actual multiple-node execution. Those future steps were not performed here.','Stage 5: 16 final-result sets and 28 candidate sets independently recalculated')
bullets(s,['Reproducible PySpark approximation of six paper-supported variants','Measured matched GBT gains; unsuccessful ridge tuning reported honestly','690 prior artifacts preserved; no Stage 5 retraining','Future: untouched temporal data, sensor-only ablation, real cluster benchmark'],size=22)

s=slide('Questions','Invite questions on split integrity, leakage, Spark architecture and the negative ridge result. Be ready to explain that PT08.S1(CO) differs from CO(GT), that a training-mean baseline is not the test mean used in R², and that validation success need not transfer to test data. Direct detailed reference questions to the report bibliography and reproducibility questions to the demonstration guide.','References: report [1–10]; primary DOIs shown below',True)
text(s,.8,1.2,11.5,1.2,'Questions & discussion',42,WHITE,True)
text(s,.85,3.0,11.5,1.2,'What is reproducible?\nWhat is provisional?\nWhat would require new evidence?',28,'B8E0E6')
text(s,.85,5.3,11.5,1.2,'Paper: 10.67065/f1nggh35   •   Data: 10.24432/C59K5F\nRandom forests: 10.1023/A:1010933404324\nGradient boosting: 10.1214/aos/1013203451',15,'B8E0E6')
P.core_properties.title='Performance Evaluation and Optimization of Air Quality Prediction Models Using Apache PySpark';P.core_properties.author='[Student name]'
P.save(S/'Project_Presentation.pptx')
(S/'Presentation_Script.md').write_text('# Presentation script\n\nSuggested delivery: 10–12 minutes plus questions. Aim for 35–50 seconds per content slide; keep the title and question slides brief. The same text is embedded in each slide’s speaker notes. Replace identity placeholders before submission.\n\n'+'\n'.join(script))
(S/'presentation_content.json').write_text(json.dumps(spec,indent=2)+'\n')
print('Slides:',len(P.slides),'all with speaker notes')
