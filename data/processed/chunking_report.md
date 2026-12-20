# Chunking Report

Total chunks: **214**. Parent sections: **84**.
Tokens: average **546.37**, minimum **239**, maximum **786**.
Counting method: unicode word-or-punctuation tokens (offline; not model BPE).
Empty chunks: **0**. Below-target chunks: **11**. Near duplicates removed: **0**.

## Chunks per source

| Source | Chunks |
| --- | ---: |
| ai_agent_memory_handout_v2.pdf | 8 |
| Rag_Evals_Handout.pdf | 5 |
| RAG_Patterns_and_Retrieval_Strategies_Handout.pdf | 8 |
| TGA-RAG-Handout-01-Beyond-Prompting.pdf | 2 |
| TGA-RAG-Handout-02-Context-Engineering (1).pdf | 2 |
| TGA-RAG-Handout-03-Vector-Databases (1).pdf | 2 |
| TGA-RAG-Handout-04-Chunking-Embedding-Retrieval (1).pdf | 2 |
| TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf | 2 |
| TGA-RAG-Handout-06-RAG-Pipeline-Architecture.pdf | 2 |
| TGA-RAG-Handout-07-Evaluating-Retrieval-Quality.pdf | 2 |
| TGA-RAG-Handout-08-GraphRAG-Structured-Retrieval.pdf | 2 |
| Vectorless_vs_Vector_Retrieval_Handout.pdf | 5 |
| Week_2_Office_Hours_Handout.pdf | 3 |
| Week_2_Session_1_Live_Chat_Handout.pdf | 8 |
| Week_2_Session_2_Live_Chat_Handout.pdf | 8 |
| Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 6 |
| gen-academy-rag-session-1-transcript.txt | 69 |
| gen-academy-rag-session-2-transcript.txt | 78 |

## Limitations

- Overlap is 100 PDF/OCR tokens or 80 transcript tokens within a parent section; independent sections do not overlap.
- Short chunks retain intact units or section remainders; no padding or invented text is added.
- Headings and section groups are heuristic; OCR artifacts and PDF table/column reading order require review.
- Transcript timestamps are source turn labels, not word-aligned timings. Level mixed is an unclassified default.

## Below-target chunks

| Chunk ID | Source | Tokens |
| --- | --- | ---: |
| chunk_0cf10d3ced9d6fcf382a | Rag_Evals_Handout.pdf | 311 |
| chunk_e2f4a2f1a28b4339dd8c | Week_2_Session_1_Live_Chat_Handout.pdf | 364 |
| chunk_77992de37e795c1a77f5 | Week_2_Session_1_Live_Chat_Handout.pdf | 418 |
| chunk_707d6ed15d32c5e8a478 | Week_2_Session_2_Live_Chat_Handout.pdf | 399 |
| chunk_730e9adf811e56151935 | Week_2_Session_2_Live_Chat_Handout.pdf | 425 |
| chunk_ea4a5e8637f36b463b55 | Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 404 |
| chunk_178ee39dc31494975121 | gen-academy-rag-session-1-transcript.txt | 239 |
| chunk_3415eb5c151d5338a32b | gen-academy-rag-session-2-transcript.txt | 274 |
| chunk_a336f42da5a537624372 | gen-academy-rag-session-2-transcript.txt | 349 |
| chunk_99040515fb9a34752a43 | gen-academy-rag-session-2-transcript.txt | 246 |
| chunk_134188ea495d867c6f90 | gen-academy-rag-session-2-transcript.txt | 371 |

## Five full sample chunks

### chunk_7a5b6813a0406411b134

Source: TGA-RAG-Handout-01-Beyond-Prompting.pdf; pages: [1, 2, 3]; tokens: 622.
Heading: Beyond prompting and RAG foundations / BEYOND
PROMPTING / WHAT A PROMPT
CAN AND CANNOT DO / INSTRUCTIONS AND INFORMATION HAVE DIFFERENT ROLES / HOW GROUNDING
SUPPLIES EVIDENCE / A BASIC GROUNDED ANSWER

```text
WEEK 2 | HANDOUT 01

BEYOND
PROMPTING

Why enterprise AI needs evidence, access and checks

A clear instruction is a useful beginning. To answer company-specific questions,
AI also needs relevant information and a system that can retrieve it. Learn where
prompts help, where they fall short, and how grounding connects an answer to
evidence.

Can I claim a monitor?

Policy + evidence
Grounded answer

Mastering Agentic AI Certification

WEEK 2 | HANDOUT 01

WHAT A PROMPT
CAN AND CANNOT DO

A prompt is the instruction and information supplied to an AI model. It can guide tone, format
and task behaviour, but it does not create access to unavailable facts.

Start with one employee question

Our fictional employee policy assistant receives: "Can I claim reimbursement for a
home-office monitor?" The instruction "Use company policy and answer accurately" names a
requirement. If no policy is available, the system still lacks the evidence needed to meet it.

What prompting can improve

What prompting cannot supply

A prompt can define the audience, request
a concise answer, specify an output format
and tell the model to acknowledge
uncertainty. Clear examples can
demonstrate the desired behaviour.

An instruction cannot automatically fetch
an internal policy, authenticate an
employee or read a live reimbursement
balance. These require supplied documents
or connected systems, with permissions
enforced by the application.

INSTRUCTIONS AND INFORMATION HAVE DIFFERENT ROLES

Instruction
Explain the reimbursement rule.

Evidence
Applicable policy and employee
details.

A requirement to use evidence does not make the evidence available.

A better starting point

Specify both the task and the evidence route: retrieve the applicable policy, check whether it
answers the question, then explain the rule with a source reference. If eligibility depends on
missing employee details, ask a focused follow-up.

Good prompts guide behaviour. Reliable company-specific answers also need the
right information.

Mastering Agentic AI Certification
02

WEEK 2 | HANDOUT 01

HOW GROUNDING
SUPPLIES EVIDENCE

Grounding means connecting an answer to supplied or retrieved evidence.
Retrieval-Augmented Generation, or RAG, is one way to provide that evidence at answer
time.

Retrieve, augment, generate

Retrieval finds potentially useful information. Augmentation places selected evidence
alongside the question and instructions. Generation asks the model to produce a response
using that context. The company knowledge remains in its source systems and indexes
rather than being learned afresh by the model.

A BASIC GROUNDED ANSWER

Question

Context
Rule + question

Answer
Explain + cite

Monitor
eligibility?

Retrieve
Applicable
policy

RAG provides evidence at runtime; it does not retrain the model.

Choose the applicable source

Keep the source attached

Retain document IDs, section names and
links when retrieving passages. This lets
the answer cite the evidence and gives a
reviewer a route back to the underlying
document.

For the monitor question, search the
current remote-work policy and identify its
location, employee category and effective
date. A related travel policy or an expired
version may be a convincing but unsuitable
match.

Illustrative response behaviour

If the policy lists equipment but omits monitors, the assistant should explain the gap rather
than invent eligibility. If the policy requires manager approval, the answer should state that
condition. The actual outcome must follow the retrieved policy.

Retrieve applicable evidence, preserve its source, and avoid filling evidence gaps
with guesses.

Mastering Agentic AI Certification
03
```

### chunk_061767cd01849bbae941

Source: TGA-RAG-Handout-04-Chunking-Embedding-Retrieval (1).pdf; pages: [1, 2, 3]; tokens: 545.
Heading: Chunking, embeddings and retrieval / CHUNK DOCUMENTS
WITHOUT LOSING MEANING / KEEP A CONDITION WITH ITS RULE / EMBED CONTENT
WITH A CLEAR CONTRACT

```text
WEEK 2 | HANDOUT 04

CHUNK. EMBED.

RETRIEVE.

Prepare documents so the right evidence can be found

Retrieval quality begins before the first question. How you split, represent and
index a document shapes which evidence can be found later. Learn practical
strategies and their trade-offs through a fictional remote-work policy.

CHUNK 1

CHUNK 2

CHUNK 3

Searchable evidence

Mastering Agentic AI Certification

WEEK 2 | HANDOUT 04

CHUNK DOCUMENTS
WITHOUT LOSING MEANING

Chunking divides a document into smaller retrievable units. The aim is a useful piece of
evidence, not just a slice that fits a token limit.

KEEP A CONDITION WITH ITS RULE

Heading
Remote-work equipment

Rule
Monitors may be reimbursed.

One useful chunk
Heading + rule + approval
condition

Condition
Approval must be recorded.

Fictional policy text. Heading + rule + condition form a useful evidence unit.

Keep the rule and its conditions together

Suppose the remote-work policy lists eligible equipment in one paragraph and an approval
requirement in the next. Separating them can retrieve the rule without its condition. Preserve
headings, section relationships and the context needed to interpret each passage.

Fixed and structure-aware splits

Semantic splits and overlap

Fixed-size splitting uses a chosen length,
usually measured in tokens or characters.
Structure-aware splitting follows headings,
paragraphs or other document boundaries.
Both need checks for sections that are too
long or depend on adjacent content.

Semantic chunking tries to keep related
statements together. Overlap repeats some
boundary text to preserve continuity, but
increases storage and duplicate results. No
method or chunk size wins universally;
evaluate on your documents and questions.

Handle more than plain paragraphs

Retain table headers with rows, preserve numbered procedures and extract PDF text in the
correct reading order. Repeated footers and broken columns can create noisy chunks.
Inspect samples after parsing before embedding the entire collection.

Chunk around meaning and document structure, then test whether each unit
supports a complete answer.

Mastering Agentic AI Certification
02

WEEK 2 | HANDOUT 04

EMBED CONTENT
WITH A CLEAR CONTRACT

The embedding stage converts each searchable unit into a numerical representation. Its
configuration must stay compatible between indexing and querying.

Define what the model will encode

Decide whether a chunk includes its heading, a short source-grounded context description
and the passage itself. Save the original text and provenance separately. An added
description can help retrieval, but generated enrichment must be checked for invented or
altered facts.

Match the task and language

Version the representation

Evaluate embedding models on questions
like those users actually ask. A model
suited to short semantic similarity may not
be best for specialist policy queries. Follow
model guidance for query and document
encoding, normalization and similarity
metrics.

Record the embedding model,
configuration, dimensions and processing
version. Do not mix incompatible vectors in
a search space. When these settings
change, re-embed affected documents and
verify query compatibility before switching
the application.
```

### chunk_1dca97987e6a69a57a29

Source: Rag_Evals_Handout.pdf; pages: [1, 2, 3]; tokens: 558.
Heading: RAG evaluation / RAG EVALS / QUERY RETRIEVE GENERATE EVALUATE / TABLE OF CONTENTS / ABOUT THIS HANDBOOK / Executive Summary / Retrieval Evals / Generation Evals / Final Takeaways / EXECUTIVE SUMMARY / WHY IT MATTERS / G Q Y ~ / FIND THE FAILURE IMPROVE RETRIEVAL REDUCE COMPARE CHANGES PREVENT REGRESSIONS

```text
- THE GEN ACADEMY
Al HANDBOOK SERIES

RAG EVALS

Measuring whether your RAG system retrieves the right
evidence and generates the right answer.

A practical guide to evaluating RAG systems across retrieval
quality, groundedness, relevance, correctness,
and end-to-end performance.

QUERY RETRIEVE GENERATE EVALUATE

MEASURE.
DIAGNOSE.
IMPROVE.

READING TIME DIFFICULTY
15 MINUTES INTERMEDIATE

You cannot improve a RAG system reliably
if you cannot measure where it fails. 99

THE GEN ACADEMY

R THE GEN ACADEMY
“= AlHANDBOOK SERIES

PAGE 02

TABLE OF CONTENTS

A roadmap to evaluating, diagnosing,
and improving RAG systems.

la

ABOUT THIS HANDBOOK

This handbook is a practical guide to
evaluating RAG systems across retrieval
and generation.

It is written for builders and engineers
who want to move beyond checking
whether an answer “looks right” and
systematically measure where their
RAG pipeline succeeds or fails.

READING TIME
15 MINUTES

DIFFICULTY
INTERMEDIATE

Some familiarity with RAG, embeddings,
retrieval, and LLM workflows is
recommended.

AUDIENCE

Al engineers, developers, technical
leads, and builders designing or
improving RAG applications.

PREREQUISITES
* Basic understanding of RAG

¢ Familiarity with embeddings and retrieval

* Basic understanding of LLM applications

01

02°

03°

04
05

06 |

Executive Summary

What RAG evaluation is, why it matters,
and the key evaluation layers.

Evaluate the RAG Pipeline

Where RAG systems fail and
what to measure at each stage.

Retrieval Evals

Precision, recall, ranking,
and context quality.

Generation Evals

Groundedness, relevance,
correctness, and completeness.

Building a RAG Eval System

Eval datasets, judges, regression
tests, and continuous evaluation.

Final Takeaways

Core principles and a practical
RAG evaluation checklist.

“px. THE GEN ACADEMY
“*# Al HANDBOOK SERIES PAGE 0%

EXECUTIVE SUMMARY

RAG evaluation measures whether a THE RAG EVAL MODEL

system retrieves the right evidence
and uses that evidence to generate
a useful answer. m4 a4 7 —_

Roads apewenerepe hes get QUERY RETRIEVE | CONTEXT GENERATE § ANSWER
tell you whether the pipeline is reliable.

Evaluation helps separate retrieval —-- | | —

failures from generation failures, so RETRIEVAL EVALS GENERATION EVALS END-TO-END EVALS

Did we find the Did we use the Did we answer
right evidence? evidence correctly? the user well?

you know what to improve.

WHAT ARE RAG EVALS?

RAG evals are systematic tests used to measure the quality of a Retrieval-Augmented
Generation pipeline. Instead of relying on whether responses simply “look good,”

they provide measurable signals for retrieval quality, groundedness, relevance,
correctness, and overall system performance.

WHY IT MATTERS
G Q Y ~
FIND THE FAILURE IMPROVE RETRIEVAL REDUCE COMPARE CHANGES PREVENT REGRESSIONS

Identify whether Measure whether Uo ene nee Evaluate changes Catch cases where

the problem begins relevant evidence Check whether to chunking, a system change
in retrieval or is found and generated claims retrieval, reranking, improves some
generation. ranked well. are supported by prompts, and queries but makes
retrieved context. models. others worse.
```

### chunk_941e952d8dc36c35a794

Source: Vectorless_vs_Vector_Retrieval_Handout.pdf; pages: [1, 2, 3]; tokens: 517.
Heading: Vectorless versus vector retrieval / QUESTION IDENTIFY CHOOSE
INFORMATION NEED RETRIEVAL / WORDS — LEXICAL MEANING — VECTOR FIELDS — SQL CONNECTIONS — GRAPH / DATABASE = RETRIEVAL STRATEGY / TABLE OF CONTENTS / ABOUT THIS HANDBOOK / Executive Summary / Hybrid & Multi-Source Retrieval / Final Takeaways / EXECUTIVE SUMMARY / THE RETRIEVAL MENTAL MODEL / CHOOSE
THE SIGNAL / RETRIEVE
EVIDENCE / WORDS
LEXICAL / FULL-TEXT

```text
THE GEN ACADEMY

Al HANDBOOK SERIES

VECTORLESS Vs
VECTOR RETRIEVAL

Where SQL, Vector & Graph Databases Fit

Not every retrieval problem requires dense embeddings. Some questions
depend on exact words, some on semantic meaning, some on structured
fields, and others on relationships.

PAGE 01

The goal is not to choose one database for everything.
It is to retrieve the right evidence using the right signal.

_— ——. — ——. ——_—__——.
i
|

>
ae

QUESTION IDENTIFY CHOOSE
INFORMATION NEED RETRIEVAL

eo oy

WORDS — LEXICAL MEANING — VECTOR FIELDS — SQL CONNECTIONS — GRAPH

Find exact terms Find content similar Find facts in Find relationships
and phrases. in meaning. structured records.

DATABASE = RETRIEVAL STRATEGY

A single data platform may support multiple retrieval methods
such as lexical search, vector search, SQL queries, or graph traversal.

READING TIME DIFFICULTY
15 MINUTES ll INTERMEDIATE

The best retrieval architecture starts with the question, oa
not the database.
— THE GEN ACADEMY

py. THE GEN ACADEMY
““¥ Al HANDBOOK SERIES

4

PAGE 02

TABLE OF CONTENTS

A roadmap to choosing the right retrieval architecture

for your data and questions.

a

ABOUT THIS HANDBOOK

This handbook explains vectorless and vector
retrieval, and where SQL, vector, and graph
systems fit.

It is written for builders who want to choose
retrieval strategies based on the evidence a
query actually requires, rather than defaulting
to one database or retrieval method for
every problem.

CONTENTS

Executive Summary

The retrieval landscape and 03
the core mental model.

READING TIME
15 MINUTES

Vectorless vs Vector Retrieval

Exact signals versus 04
semantic similarity.

DIFFICULTY
INTERMEDIATE

Some familiarity with RAG, databases,
embeddings, and search is recommended.

SQL vs Vector vs Graph

Three data models and 05
their retrieval strengths.

AUDIENCE

Al engineers, developers, technical leads,
and builders designing retrieval systems
for Al applications.

Hybrid & Multi-Source Retrieval

How multiple retrieval 06
signals can work together.

PREREQUISITES
¢ Basic understanding of RAG
e Familiarity with databases

e Basic understanding of embeddings
and search

Choosing the Right Strategy

A practical decision framework O07
for retrieval architecture.

Final Takeaways

Core principles and 08
a builder checklist.

‘N

Rx. THE GEN ACADEMY
\~ Al HANDBOOK SERIES

PAGE 03

EXECUTIVE SUMMARY

Retrieval is not one technology. A system can find evidence using exact text,
semantic similarity, structured queries, relationships, or a combination of these signals.
The right approach depends on what makes information relevant to the question being asked.

THE RETRIEVAL MENTAL MODEL

QUESTION

—>

WHAT DOES
RELEVANCE MEAN?

_<

CHOOSE
THE SIGNAL
RETRIEVE
EVIDENCE

Aa

WORDS
LEXICAL / FULL-TEXT

Find exact terms, phrases,
identifiers, and domain-
specific language.

Examples:
BM25 - Keyword Search -
Full-Text Search
```

### chunk_1032dec47d82106bc9a3

Source: gen-academy-rag-session-1-transcript.txt; pages: transcript; tokens: 518.
Heading: RAG Session 1

```text
Well, happy Saturday for folks who are joining now. I'm gonna quickly share my screen, and we'll get started.

Okay, awesome. So, folks, last week we covered all the GenAI LLM fundamentals, and this week is going to be all about context engineering and RAG.

And there's a specific reason why we have designed the curriculum in this specific way, because it builds one on top of the other, right? Like, and a lot of you were asking this even in the previous session regarding the projects.

The reason we have deliberately designed it in this way is because when you do it this way, you can also build upon your projects. So, the

projects that you're going to be working in week one, it's mostly going to be Vipe-coded, very, very, like, you know, lightweight application, which can be, like, your prototype, or like a V1 of what you're building.

And over these weeks, Everything that we are going to be teaching you, that compounds

Layer by layer, into the same application if you want, or you could totally choose to build a completely different application on a completely different use case. It's totally up to you.

But it sort of, like, layers one on top of the other, so that way, it is going to help you understand how you incrementally increase the complexity on building these systems. So we wanted to be intentional about it, and that's exactly why we have prepared it this way, right? So this week, we're going to be covering context engineering and RAG, which primarily solves for what is the data which your agent

as…

available, or your model has available, using which it's able to produce certain kind of results, right? That's what's the logic for context engineering, and RAG being one of the methodologies for you to do that.

Now, before we get into everything, just wanted to understand how are people feeling so far? It's only been week one. I am, really hoping people are somewhere in the middle, or on the right. Over the next few weeks, I am sure you'll get to the left.

So, just for now, I'm hoping you're at least on the center or the right.

I get very excited to see people are bummed.

You should be pumped.

There's just so many new things to learn.

An Amol is also bumped. Amol.

Trying to connect the threads, okay. Codex is helping, awesome.
```

