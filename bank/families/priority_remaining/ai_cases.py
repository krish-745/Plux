"""Original practice cases for the remaining AI priority skills.

The tuples with prose answers are authored judgment keys. Numeric cases use
executable calculations and worked results. References support the terminology
and operation semantics used by the authored scenarios.
"""

from fractions import Fraction
from math import ceil, floor, prod

REFERENCES = {
    "containers_docker": "https://docs.docker.com/get-started/docker-concepts/the-basics/",
    "multimodal_models": "https://huggingface.co/docs/transformers/tasks/visual_question_answering",
    "positional_encoding": "https://arxiv.org/abs/1706.03762",
    "question_answering": "https://huggingface.co/docs/transformers/tasks/question_answering",
    "retrieval_augmented_generation": "https://arxiv.org/abs/2005.11401",
    "x_ad_click_prediction": "https://developers.google.com/machine-learning/crash-course/classification",
    "x_agent_frameworks_langchain_llamaindex": "https://docs.langchain.com/oss/python/langgraph/durable-execution",
    "x_annotation_tools": "https://labelstud.io/guide/",
    "x_data_collection": "https://developers.google.com/machine-learning/data-prep",
    "x_feature_importance": "https://scikit-learn.org/stable/modules/permutation_importance.html",
    "x_image_classification": "https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial.html",
    "x_inference_optimization_vllm": "https://docs.vllm.ai/en/latest/",
    "x_instruction_tuning": "https://arxiv.org/abs/2210.11416",
    "x_llm_evaluation_benchmarks": "https://huggingface.co/docs/lighteval/",
    "x_model_choice": "https://developers.google.com/machine-learning/crash-course/production-ml-systems",
    "x_model_serving_fastapi": "https://fastapi.tiangolo.com/tutorial/",
    "x_scikit_learn": "https://scikit-learn.org/stable/common_pitfalls.html",
    "x_stemming_lemmatization": "https://www.nltk.org/book/ch03.html",
}


CASES = {
    "containers_docker": [
        ("A developer wants three isolated running instances of one packaged service. Should the team create three distinct images or start three instances of one image?",
         "Start three containers from one image", ("Build a new image per process", "Run one container with three tags", "Push the image three times without starting it"),
         "An image is a packaged template. Each running container is a separate instance.", "Distinguish the packaging artifact from a running instance.", "Count how many instances the requirement calls for and how many different templates it requires."),
        ("A charting service must keep its saved charts when its stopped container is removed and replaced. Which storage choice meets that requirement?",
         "A named volume mounted at the charts path", ("The removed container's writable layer", "A temporary in-memory mount", "An environment variable containing the charts directory name"),
         "Data written to a named volume outlasts the particular container when the replacement mounts the same volume.", "Consider which storage has a lifecycle independent of the process.", "Follow the data through removal and replacement."),
        ("The web process listens only on container port 8080. The laptop must reach it on host port 9000. In host:container order, which mapping satisfies both values?",
         "9000:8080", ("8080:9000", "9000:9000", "8080:8080"),
         "Docker forwards traffic from the first (host) port to the second (container) port.", "Locate the client and then the listener.", "Match the first slot to the laptop and the second slot to the process."),
        ("Four ordered image-build steps take 2, 14, 3 and 8 seconds when run. The cache reuses steps before the first changed input and rebuilds that step and all subsequent steps. Only the input to step three changes. Ignoring cache lookup overhead, what is rebuild time?",
         "11 seconds", ("3 seconds", "25 seconds", "27 seconds"),
         "Only steps three and four rerun, so their 3 and 8 seconds add to 11.", "Walk the build steps in order.", "Identify the first command with a changed input, then account for subsequent steps."),
        ("Builder and runtime layers total 700 MB and 110 MB respectively. The compiled artifact adds 18 MB to the final runtime stage, which copies no other builder files. Ignoring metadata and shared-layer accounting, how big is the final image in MB?",
         "128", ("810", "828", "718"),
         "Only the 110 MB runtime layers and the copied 18 MB artifact belong to the final stage, for 128 MB.", "Keep separate accounts for the two stages.", "Count the runtime base plus files deliberately brought across the stage boundary."),
        ("A Dockerfile installs a build tool in one layer and deletes it in a later layer. An engineer wants its bytes absent from the image distributed to others. Which change reliably achieves this goal?",
         "Build in an earlier stage and copy only the output to a fresh runtime stage", ("Delete the file in one more later layer", "Rename the image tag", "Run the container with no published ports"),
         "Deleting a file later hides it in the combined filesystem while the older layer can still contain the bytes. A fresh final stage leaves the build layer behind.",
         "Distinguish what is visible at runtime from what is distributed.", "Trace which layers are ancestors of the final stage."),
    ],
    "multimodal_models": [
        ("A service accepts a photograph of a plant and a spoken question, then returns written advice. Which inputs must the system interpret to address the whole request?",
         "Image and audio", ("Image and written output", "Audio and written output", "Written output only"),
         "The photo provides visual evidence and the question arrives as sound. Written advice is the output.", "Separate what enters the model from what it emits.", "List the media carrying evidence before any response is produced."),
        ("A gallery wants a typed description to rank its existing photographs without generating new images. Which model property supports scoring the query against each photo?",
         "Text and image embeddings in a comparable representation space", ("Image embeddings whose index has no compatible query encoding", "A tokenizer that accepts only text", "A decoder that returns audio without a similarity score"),
         "Cross-modal similarity needs image and query representations whose scores share meaning.", "The task is retrieval by similarity.", "Ask how a typed query and a photograph could be compared on the same scale."),
        ("A speech token occurs at 270 ms. Candidate video frames are at 160, 240, 320 and 400 ms. Under a nearest-timestamp multimodal alignment rule, which frame pairs with the token?",
         "240 ms", ("160 ms", "320 ms", "400 ms"),
         "The absolute gaps are 110, 30, 50 and 130 ms. The smallest gap belongs to the 240 ms frame.",
         "Compare the times of the two streams.", "Find the frame with the smallest absolute distance from the audio time."),
        ("A multimodal test gains accuracy when captions accompany images. Captions were copied from answer labels in this split. Which experiment tests whether the model uses visual evidence?",
         "Compare with and without the images on a split whose captions omit labels", ("Keep the leaking captions and increase their length", "Remove the labels only after scoring", "Evaluate text generation speed on the same leaked split"),
         "Removing caption leakage and ablating the images isolates the effect of visual information.", "An input might reveal the target before the model sees the image.", "Control the leaking channel and vary the visual channel."),
        ("A visually grounded benchmark has paired examples with the same prompts and varied visual evidence. The correct answer pairs are (3, 5), (7, 2), (4, 1) and (8, 6), respectively. A model predicts (3, 5), (7, 7), (4, 1) and (5, 6). What fraction of pairs have both answers correct?",
         "1/2", ("3/4", "1/4", "1"),
         "The first and third pairs match in both places. Two fully correct pairs out of four give one half.",
         "The metric counts example pairs as units.", "Compare both entries in each pair before counting that pair as successful."),
        ("A model scores possible video answers with 2 × visual evidence + audio evidence. The visual scores for candidates J, K, L and M are 1, 2, 4 and 0. Their audio scores are 4, 3, 0 and 6. Which candidate wins?",
         "L", ("J", "K", "M"),
         "The four scores are 6, 7, 8 and 6. L is the only candidate with score 8.",
         "Use both sources for each candidate.", "Apply the weight only to visual evidence before adding the audio score."),
    ],
    "positional_encoding": [
        ("A fixed toy encoding adds p = [0, 2] to token embedding [4, 1]. Which pair is sent to the next block?",
         "[4, 3]", ("[0, 2]", "[4, 1]", "[4, 2]"),
         "Elementwise addition gives [4 + 0, 1 + 2].", "Pair the coordinates in the same positions.", "Add one number from each vector at every coordinate."),
        ("A sequence has the same token twice, embedded by the same lookup vector. What supplies different representations for the two occurrences before the first attention block when additive encodings are used?",
         "Their different position vectors", ("A second vocabulary index for the same word", "Their shared lookup vector alone", "A larger output vocabulary"),
         "The embedding component is equal, but distinct position vectors separate the two occurrences.", "The two lookups give the same result.", "Find the input term indexed by sequence location."),
        ("A toy relative rule adds b(j − i) where b(−1) = 2, b(0) = 0 and b(1) = −1. Query position is 6 and key position is 5. What bias is added?",
         "2", ("0", "−1", "5"),
         "Key minus query is 5 − 6 = −1, so the rule looks up b(−1).", "Read the subtraction order in the definition.", "Calculate the signed index difference before the table lookup."),
        ("Consider two query/key pairs (1, 4) and (5, 8). Which quantity is guaranteed to be equal for both under a relative attention bias that depends only on key index minus query index?",
         "Their relative bias", ("Their absolute query encoding", "Their absolute key encoding", "Their token-content attention score"),
         "Both offsets equal +3, so the same input to the relative bias function gives the same result.", "Compare offsets rather than locations.", "Subtract the first component from the second for each pair."),
        ("A learned absolute-position table has 32 rows of width 12. The team changes the maximum encoded length to 48 and initializes only the additional rows. How many scalar parameters are added?",
         str((48 - 32) * 12), ("16", "48", "576"),
         "The table gains 16 new rows. Each contains 12 scalars, giving 192.", "Count new rows before counting entries.", "Subtract the old length from the new length and multiply by the embedding width."),
        ("An attention test shifts every real token by one slot and masks the inserted padding completely. For the same pair of real tokens, which positional mechanism as defined preserves its bias under this shift?",
         "A bias indexed only by the signed difference of their indices", ("A bias determined by the original absolute query index", "A learned and independently varying bias for each absolute key index", "A rule that adds the sum of the absolute indices"),
         "Adding the same shift to both indices cancels in the difference. The other stated rules depend on absolute locations.",
         "Apply the shift to both token positions.", "Look for a positional quantity that cancels a common additive shift."),
    ],
    "question_answering": [
        ("The source says 'The ferry leaves from Pier 4 at 09:30.' An extractive QA model answers 'Where does the ferry leave from?' Which answer is the appropriate extracted span?",
         "Pier 4", ("09:30", "The ferry", "leaves from"),
         "The question asks for a location, which is the pier's name in the context.", "What answer type does the question word request?", "Find the shortest span containing the required location."),
        ("An extractive QA service may return an empty answer. The source gives a shop's opening time but never its closing time. A visitor asks when it closes. What output is warranted?",
         "An empty answer indicating insufficient evidence", ("The opening time copied as the closing time", "A guessed closing time", "A different shop's name as an answer span"),
         "The requested fact is absent from the source. The service is permitted to abstain.", "Check whether the requested fact is present.", "Distinguish the available time from the specific time asked for."),
        ("The question asks who approved a permit. The text says 'Ruth drew the plans. Omar approved the permit.' A model yields 'Ruth'. What kind of error was made?",
         "The model selected the wrong entity for the stated relation", ("The text lacked the required relation", "The answer was factually supported but formatted as a sentence", "The model used an answer outside the paragraph"),
         "Ruth appears in the source but is associated with drawing plans, whereas approval is attributed to Omar.", "Find the action in the question.", "Bind the answer to its verb in the source sentence."),
        ("A task gives an extractive QA model overlapping document windows. Which answer aggregation preserves a valid passage span?",
         "Score complete start/end pairs within the same window", ("Take the best start from one window and best end from a disconnected window", "Always combine two top answer fragments in reverse order", "Choose only end tokens independently of span starts"),
         "A span must be contiguous within an observed window. Matching a start and end across unrelated windows can produce invalid spans.",
         "A span is a contiguous range.", "Reject pairs whose endpoints cannot describe one observed range."),
        ("For normalized token F1, the gold answer contains 'stone arch bridge' and the prediction contains 'arch bridge'. Precision is 2/2 and recall is 2/3. What is F1?",
         "4/5", ("2/3", "1", "5/6"),
         "The harmonic mean is 2(1)(2/3)/(1 + 2/3) = 4/5. The prediction misses one of three gold tokens.", "Precision and recall enter a harmonic mean.", "Multiply the two terms, double the product, then divide by their sum."),
        ("A QA pipeline retrieves five source passages. The answer-bearing passage is first under an oracle retriever, yet the reader still returns an unsupported answer. What failure is demonstrated under this test?",
         "A reader failure despite available evidence", ("A failure to retrieve the answer-bearing passage", "An indexing failure proved by the rank being too low", "An inability to test the reader because retrieval worked"),
         "The reader received the correct evidence ranked first. Its unsupported answer therefore exposes a downstream failure in this test.",
         "The retriever has been replaced for this test.", "Check which stage had the evidence it needed but still produced an incorrect output."),
    ],
    "retrieval_augmented_generation": [
        ("A retrieval-augmented generator has room for 240 source tokens. Ranked passages have lengths 80, 110, 70 and 60 tokens. It reads in order, stops at the first passage that will not fit and never splits passages. How many passages reach the generator?",
         "2", ("1", "3", "4"),
         "The first two use 190 tokens, and the third would bring the total to 260, exceeding the budget.", "Track the remaining budget before admitting another passage.", "Accumulate complete passages in rank order until the next would exceed the budget."),
        ("After a policy update, a retrieval-augmented assistant cites text available only in the old version of its index. Which first change directly makes the new policy findable?",
         "Refresh the indexed passages and their metadata", ("Raise sampling temperature", "Widen the answer font", "Make the prompt's output-token limit smaller"),
         "Updating the index updates the retrievable evidence. Sampling and formatting parameters leave the stale index intact.",
         "The old version comes from the search layer.", "Refresh the stored data the retriever reads."),
        ("The three passages ranked highest for a question have document IDs X, Y, Z. Only Y contains the answer. What is retrieval hit@2, defined as one when any of the first two documents contains the answer?",
         "1", ("0", "1/2", "2"),
         "Y is rank 2 and is included in the first two results. The defined hit indicator is binary.", "Look only at the requested prefix of the ranking.", "Check for existence of an answer-bearing document before counting anything else."),
        ("Retrieval sends a correct refund clause to the generator. The answer states a different deadline, then links to the retrieved clause as its citation. Which check detects the failure?",
         "Test whether the cited clause supports the claimed deadline", ("Check only that the retrieved link exists", "Count only the number of output tokens", "Confirm that the passage ranked first"),
         "A functioning link is weaker evidence than a statement it actually entails. The clause and answer disagree on the deadline.",
         "A citation must support the nearby claim.", "Compare the deadline printed in the answer with the deadline present in its cited passage."),
        ("Four queries have gold-source ranks 1, 5, 3 and absent. For mean reciprocal rank, an absent source contributes zero. What is the mean reciprocal rank as an exact fraction?",
         str((1 + Fraction(1, 5) + Fraction(1, 3)) / 4), ("3/4", "23/15", "1/3"),
         "The reciprocal-rank contributions are 1, 1/5, 1/3 and 0. Their sum is 23/15 and dividing by four gives 23/60.",
         "Convert each query to its own reciprocal score.", "Use zero for the missing answer and divide the total by the number of queries."),
        ("A system must answer a question using a table that is split by the chunker into a header-only chunk and rows with numeric cells but no column names. What indexing change most directly repairs the evidence?",
         "Preserve the relevant header with each row group", ("Remove row groups and retain only the header", "Keep chunk boundaries and increase temperature", "Encode each number in a chunk with all labels stripped"),
         "The answer needs the relationship between names and values. Grouping the header with rows restores those links within retrievable text.",
         "The same number can mean different things under different headers.", "Address local evidence lost across the current chunk boundary."),
    ],
}


def add(skill, nudge, step, rows):
    CASES[skill] = [(*row, nudge, step) for row in rows]


add("x_ad_click_prediction", "Separate prediction, observed outcome and the evaluation rule.",
    "Track which impressions and labels are available at the point where the proposed action happens.", [
    ("An ad was shown 240 times with 18 clicks. What is observed click-through rate as a percentage?",
     "7.5%", ("0.075%", "13.3%", "18%"), "Divide clicks by impressions, then multiply by 100."),
    ("A model ranks ads by p(click) multiplied by the resulting click value. Ad R has probability 0.1 and value 3 credits. Ad S has probability 0.2 and value 1 credit. Which ranking follows?",
     "R above S", ("S above R", "R tied with S", "They cannot be compared"), "Expected click value is 0.3 credits for R and 0.2 for S."),
    ("A feature is 'whether this impression resulted in a click.' Training looks excellent with it, but the service must score before a display. Which description is accurate?",
     "The feature leaks a future label", ("The feature fixes position bias", "The feature adds an available input", "The feature merely changes class weighting"), "The model can read the target in training, while that event has not happened at scoring time."),
    ("In a reliability bin of 400 impressions, the model predicts an average click probability of 0.15, while 40 impressions clicked. What's the signed prediction minus observation gap?",
     "+0.05", ("−0.05", "+0.10", "+0.50"), "The observed fraction is 40/400 = 0.10. Subtract this from 0.15."),
    ("A dataset keeps every click and samples one in ten nonclicks. An evaluation estimates impression-level calibration for the original traffic. What should it do?",
     "Use an untouched representative test set or correct for the sampling probabilities",
     ("Treat the sampled click fraction as the original rate", "Treat omitted nonclicks as additional clicks", "Discard clicks from evaluation"), "Class-conditional sampling changes the observed base rate. Representative evaluation or correct weighting recovers the original design."),
    ("A recommendation variant is shown to the same user across multiple impressions. The experiment requires one consistent variant per user. Which split matches this estimand?",
     "Assign the variant once by user", ("Independently assign a variant to each impression", "Alternate variants on that user's successive clicks", "Choose variants by whether the user clicked"), "User-level assignment keeps each person's exposures in one arm and uses the declared unit of randomization."),
])

add("x_agent_frameworks_langchain_llamaindex",
    "Identify the workflow transition, persisted state, or input being passed.",
    "Trace the path that is actually allowed by the scenario before inspecting framework names.", [
    ("A workflow should retrieve only when intent equals 'lookup'. Which graph feature implements that choice directly?",
     "A conditional edge from intent classification", ("Two unconditional edges that both start", "A retriever with no path to it", "A fixed edge that always retrieves"), "The classified intent is state that a routing decision can inspect."),
    ("A review workflow pauses for a person and must continue tomorrow from the same state. What must be available after a process restart?",
     "Persisted state and a workflow identifier", ("The deleted process's memory address", "A private reference to an in-memory object", "Only the original model token count"), "A persisted checkpoint and stable identifier let the workflow find its prior state."),
    ("A workflow calls retrieval, then reranking, then synthesis. The reranker throws an error. The workflow is specified to stop on any error and did not retry. Which component has successfully completed?",
     "Only retrieval", ("Only synthesis", "Only reranking", "Both retrieval and synthesis"), "The successful retrieval precedes the failing node. Stopping blocks all downstream steps."),
    ("An indexing run has six documents with chunk counts [1, 3, 2, 4, 5, 2]. Each chunk yields one embedding. How many embeddings are written when the workflow filters the fourth document before chunking?",
     "13", ("17", "11", "4"), "The total would be 17, and the excluded document would have contributed four chunks."),
    ("A task can be replayed after a crash following an external action. What design addresses possible repetition of that action?",
     "Use the same persisted idempotency identifier for retries", ("Generate a new identifier on every retry", "Only checkpoint the empty state before each run", "Assume the completion marker always reaches disk before a crash"), "A destination that honors the same idempotency identifier can recognize a retried action."),
    ("A graph runs detector A and detector B concurrently, then joins only after both complete. A takes 130 ms, B takes 210 ms, and the join runs for 30 ms. With zero startup and scheduling overhead, what is completion time?",
     "240 ms", ("370 ms", "160 ms", "210 ms"), "Parallel completion waits on max(130, 210), and the serial join adds 30 ms."),
])

add("x_annotation_tools",
    "Follow the labeling rule and identify what should be reviewed or exported.",
    "Keep task identities and annotation states distinct as you apply the stated requirements.", [
    ("Two people independently give a label for each example. What should the tool preserve before adjudication?",
     "Both judgments and their separate annotator identifiers", ("Only the first judgment", "One judgment chosen at random", "A count with no example identifiers"), "The adjudicator needs both judgments and which annotation each belongs to."),
    ("A review tool marks labels draft, submitted or approved. The training exporter may include approved labels only. Which filter does it need?",
     "Approval state on each annotation", ("Alphabetical order of worker aliases", "Creation time alone", "Size of the source file only"), "Approval must be read from annotation state. Time and size cannot infer it."),
    ("A project double-labels every one of 52 tasks, then assigns one third review to each of 7 disagreements. How many total labeling decisions are collected?",
     "111", ("104", "118", "59"), "Initial decisions total 104, and 7 review decisions bring the count to 111."),
    ("An image annotation project exports normalized boxes [left, top, width, height]. For an image 500 pixels wide and 200 pixels high, the box is [0.2, 0.5, 0.3, 0.4]. What is the bottom-right corner in pixels?",
     "(250, 180)", ("(150, 80)", "(100, 100)", "(250, 100)"), "Right is (0.2 + 0.3) × 500 and bottom is (0.5 + 0.4) × 200."),
    ("A label was renamed midway through annotation. An analyst must compare old and new exports. Which export feature makes the rename interpretable?",
     "A versioned label schema with a stable ID or explicit equivalence mapping", ("The label's display color only", "The original label vocabulary removed", "The alphabetic rank of each renamed label"), "Stable IDs or known equivalences let the analysts align labels across schema versions."),
    ("A quality-control workflow seeds 12 gold tasks, 32 ordinary single-review tasks and 6 ordinary double-review tasks. Each gold task is reviewed once. How many submitted judgments are needed?",
     "56", ("50", "62", "44"), "Count 12 gold, 32 single-review and 12 double-review decisions."),
])

add("x_data_collection",
    "Name the intended population and unit of observation.",
    "Compare the requested population with the event that actually enters the data.", [
    ("A survey aims to learn about every customer but is emailed only to customers who recently renewed. Which group is structurally absent from the invitation frame?",
     "Customers who did not recently renew", ("Customers with any purchase", "Customers who renew", "Every customer with a recorded response"), "The filter excludes customers who did not recently renew before they can respond."),
    ("A sensor stream records retries under the same event ID. The data table needs one row per event. Which identity belongs in the deduplication rule?",
     "Event ID", ("The number of retry attempts", "The latest processing server's name", "The order of CSV columns"), "The event ID represents the unit; retries keep that same identity."),
    ("A study collects 96 city samples and 64 rural samples, then loses one quarter of the city samples and half of the rural samples. How many remain?",
     "104", ("120", "72", "80"), "Of the city samples 72 remain, and 32 rural samples remain."),
    ("A target dataset must contain exactly seven weekday observations per three weekend observations. There are 600 weekday rows and 500 weekend rows available. What is the largest dataset that can meet the exact ratio without repeating rows?",
     "850", ("900", "1000", "1100"), "There are at most floor(600/7) = 85 blocks of seven weekdays and three weekends. Weekend rows can support more blocks, so 85 × 10 is the limit."),
    ("A model is to validate performance on previously unseen hospitals. Repeated visits by one patient and multiple patients from the same hospital exist. Which split best estimates the target?",
     "Hold out entire hospitals", ("Randomly split records from each hospital across both sets", "Hold out only the last visit for every patient", "Deduplicate records, then split visits by alternating row number"), "A hospital-level split keeps all records for the intended unseen unit outside training."),
    ("A sampling design takes 10% from 800 office tickets and 25% from 120 warehouse tickets. Inverse-probability weights are used to estimate totals. What total population count do the weighted records restore when each sampling rate is exact?",
     "920", ("110", "800", "1100"), "There are 80 office rows weighted by 10 and 30 warehouse rows weighted by 4, restoring 800 + 120."),
])

add("x_feature_importance",
    "Determine the importance definition or score used in the question.",
    "Work from the baseline and the score after the stated intervention, keeping the evaluation data fixed.", [
    ("For permutation importance, what is changed when testing one feature on a validation set?",
     "Its values are shuffled across validation rows", ("Its column is used to retrain model weights", "Its coefficient is always set to 1", "The validation labels are independently shuffled"), "The operation disrupts one input's alignment with rows and leaves the fitted model and labels intact."),
    ("A fitted linear model uses features with different scales. Someone ranks influence only by coefficient magnitudes. Why is the ranking suspect?",
     "A unit change may mean very different input movement across features", ("Linear predictions never depend on coefficients", "Feature scale has no role in raw coefficient magnitude", "Predictions are unavailable after fitting"), "Raw slope is the response to one unit. Feature units and variation affect what equal coefficient size implies."),
    ("A baseline accuracy of 0.76 falls to 0.68 after one feature's validation values are permuted. With the importance defined as baseline minus shuffled score, what is the result?",
     "0.08", ("−0.08", "0.68", "0.72"), "Subtract 0.68 from 0.76."),
    ("Three permutation runs give shuffled ROC AUC scores 0.79, 0.82 and 0.76 with baseline 0.85. What is the mean score drop?",
     "0.06", ("0.03", "0.09", "0.79"), "Their mean shuffled score is 0.79, giving a 0.06 drop."),
    ("A model uses two highly correlated measurements. Shuffling either alone barely changes accuracy, but shuffling both together causes a steep drop. Which interpretation follows?",
     "The measurements can provide overlapping predictive information", ("Both jointly are proved irrelevant", "The shuffling established a causal effect", "Correlation ensures that joint shuffling cannot change results"), "One measurement can retain much of the information that was disrupted in the other."),
    ("A fitted model's score is 0.87 intact, 0.83 when A is permuted, 0.84 when B is permuted and 0.75 when A and B are permuted together. How much larger is the joint drop than the sum of the individual drops?",
     "0.05", ("0.12", "0.07", "0.19"), "The joint drop is 0.12, while separate drops sum to 0.04 + 0.03 = 0.07."),
])

add("x_image_classification",
    "Identify what an example and its label represent.",
    "Apply the requested decision rule to the model's outputs without mixing in a different task.", [
    ("A network takes a photograph and returns probabilities for exactly one of flower, leaf or bark. Which task is it doing?",
     "Single-label image classification", ("Object detection with boxes", "Pixel-level segmentation", "Image-to-image generation"), "It predicts one class for the complete image without predicting spatial coordinates or a new image."),
    ("A single-label classifier predicts probabilities [0.1, 0.6, 0.3] for [cat, bird, dog]. Which label does argmax return?",
     "bird", ("cat", "dog", "bird and dog"), "The second score is highest."),
    ("An image dataset has 40 views of 10 items, four views per item. The evaluation must use unseen items. With two held-out items, how many photographs enter the evaluation split?",
     "8", ("2", "10", "32"), "Two items each contribute four photos."),
    ("There are 12 class-U images and 8 class-V images. The classifier correctly labels 9 U and 3 V images. What is overall accuracy?",
     "60%", ("56.25%", "75%", "37.5%"), "The number correct is 12 out of 20."),
    ("A benchmark runs random crops during training. The goal is deterministic validation of the same saved checkpoint. Which validation transformation is appropriate?",
     "Use the same specified deterministic transform for all validation runs", ("Choose a fresh random crop every validation run", "Train on the validation items before each score", "Select each image crop using its answer label"), "A fixed transform removes variability in what validation presents to the checkpoint."),
    ("For the class order [red, green, blue], a classifier outputs ranked labels [blue, red, green] on one example. The correct label is red. Which two indicators does this example contribute?",
     "Top-1 = 0 and Top-2 = 1", ("Top-1 = 1 and Top-2 = 1", "Top-1 = 1 and Top-2 = 0", "Top-1 = 0 and Top-2 = 0"), "The correct label is second, outside the first position and inside the first two."),
])

add("x_inference_optimization_vllm",
    "Focus on the bottleneck and on what work can be shared or overlapped.",
    "Keep request latency, batch throughput, and resident memory as separate quantities.", [
    ("An inference server holds previously computed attention keys and values for tokens. Which repeated work does this cache avoid during autoregressive decoding?",
     "Recomputing the earlier tokens' key/value projections on every new token", ("Computing the new token's projections", "Applying the tokenizer even once", "Choosing the next token at all"), "Reused cached projections are for earlier positions; a new token still needs computation."),
    ("Requests arrive and finish at different times. A server adds a ready request to an active decoding batch as soon as capacity frees. Which scheduling policy is illustrated?",
     "Continuous batching", ("Fixed batching with a barrier until every active request finishes", "No batching", "Training gradient accumulation"), "Batch composition changes at decode steps instead of waiting for the longest old sequence."),
    ("A cache block stores 16 tokens. The only live request needs 33 token positions. If partial blocks are allocated whole, how many blocks are required?",
     "3", ("2", "16", "33"), "Two blocks hold only 32 slots. One more block is needed."),
    ("A benchmark decodes 960 output tokens across many requests in 12 wall-clock seconds. What is aggregate throughput?",
     "80 tokens per second", ("12 tokens per second", "96 tokens per second", "800 tokens per second"), "Divide total output tokens by measured elapsed time."),
    ("A scheduler sees rising total throughput after increasing batch size, but a p95 time-to-first-token target is exceeded. What should a tuning report conclude?",
     "The throughput improvement must be evaluated against the failed latency target", ("The faster throughput guarantees lower p95 latency", "The p95 metric should be treated as total throughput", "Batch size cannot change waiting time"), "Batching can amortize work and still increase time waiting before generation starts."),
    ("A server has 18 GiB for model and live request memory, of which model weights use 10 GiB. Each active request needs 0.75 GiB of cache. Ignoring other overhead, how many such requests fit at once?",
     "10", ("11", "13", "24"), "Eight GiB remain. Ten requests use 7.5 GiB and eleven would use 8.25 GiB."),
])

add("x_instruction_tuning",
    "Separate the requested task, its training example, and the target.",
    "Trace which tokens the procedure conditions on and which outputs receive supervision.", [
    ("A training corpus pairs instructions with ideal answers. A model updates against those answers by supervised learning. What technique does this describe?",
     "Supervised instruction tuning", ("Unsupervised vocabulary sorting", "Test-only retrieval", "Random weight initialization"), "The supervision comes from desired responses to task instructions."),
    ("A training record contains separate instruction and response fields. In response-only causal tuning, which field is masked from direct loss?",
     "The instruction tokens", ("The response tokens", "Every token in both fields", "Only the longest words in the response"), "The instruction is context. Loss supervises response predictions only under the stated rule."),
    ("A batch contains pairs with response lengths of 8, 11 and 5 tokens. Instructions are fully masked and there are two masked padding tokens. How many token targets contribute?",
     "24", ("26", "16", "35"), "The loss counts 8 + 11 + 5 response tokens and excludes all padding and prompts."),
    ("The training mixture draws from two instruction sources. It samples 40 tasks from source A with three examples per task and 24 from source B with two per task. How many included examples came from B?",
     "48", ("24", "120", "168"), "Only source B is requested. Its 24 tasks each supply two examples."),
    ("A benchmark contains paraphrases of instruction records that already appeared in training. Which split policy provides a stronger test of transfer to new tasks?",
     "Group related variants by task origin before splitting",
     ("Keep each paraphrase as an unrelated row for random splitting", "Sort by response length after scoring", "Move every evaluation example to training"), "Grouping keeps paraphrases of the same origin on one side of the split."),
    ("For each of 25 tasks, a mixture starts with four examples. Five tasks are held out completely. For each retained task exactly one low-quality example is removed. How many examples remain in the tuning set?",
     "60", ("75", "80", "95"), "Twenty tasks remain, with three examples each."),
])

add("x_llm_evaluation_benchmarks",
    "Check what the benchmark computes and which comparisons it supports.",
    "Keep the dataset, answer normalization, prompt, and aggregation convention explicit.", [
    ("A benchmark defines exact match after lowercasing and stripping surrounding spaces. The reference is 'stool' and the response is ' Stool '. What is its exact match score?",
     "1", ("0", "1/2", "2"), "Both normalized strings are stool, so the binary exact match is one."),
    ("Two benchmark reports use different prompt templates and model checkpoints. What change is needed to attribute score differences to checkpoints in a controlled comparison?",
     "Evaluate both checkpoints with the same frozen protocol", ("Change the test set independently for each checkpoint", "Report fewer decimal places", "Swap both templates and checkpoints again"), "A fixed protocol makes checkpoint the intervention under comparison."),
    ("A benchmark has two tasks. The model answers 4/5 correctly on task P and 12/20 correctly on task Q. What is the unweighted mean of task accuracies?",
     "70%", ("64%", "60%", "80%"), "The two task accuracies 0.8 and 0.6 receive equal weight."),
    ("An evaluation reports coverage as the fraction attempted and selective accuracy as the fraction correct among attempts. Out of 50 questions, 25 were attempted and 20 attempted answers were correct. Which pair is correct?",
     "50% coverage, 80% selective accuracy", ("40% coverage, 50% selective accuracy", "80% coverage, 50% selective accuracy", "50% coverage, 40% selective accuracy"), "Attempted over total is 25/50. Correct over attempted is 20/25."),
    ("A multiple-choice benchmark shows a large accuracy change when the correct option moves from the first position to a random position while choices and prompts otherwise remain unchanged. What does this reveal?",
     "Accuracy is sensitive to answer position under the tested protocol", ("The new model checkpoint has different weights", "The benchmark has proved task transfer", "The reference answers became intentionally invalid"), "Only positions changed, revealing ordering sensitivity on this evaluation."),
    ("A test reports pass@2 as the fraction of problems with at least one success among two recorded attempts. The per-problem success counts are [2, 0, 1, 0, 2]. What is pass@2 by this definition?",
     "60%", ("50%", "100%", "40%"), "Three of the five problems have at least one success."),
])

add("x_model_choice",
    "Write down the hard constraints before comparing scores.",
    "Eliminate models that miss the stated requirement, then apply the objective only among survivors.", [
    ("A project must choose a model below 80 ms and maximize accuracy. Models A, B, C and D have (latency, accuracy) of (100, 0.92), (70, 0.88), (60, 0.82) and (85, 0.90). Which model wins?",
     "B", ("A", "C", "D"), "Only B and C meet the latency constraint. B has higher accuracy."),
    ("All models meet the required quality. Peak memory must be at most 4 GiB, and the cheapest qualifying model is wanted. A uses 3 GiB at 5 credits; B uses 4.5 GiB at 3; C uses 4 GiB at 4; D uses 2 GiB at 6. Which wins?",
     "C", ("A", "B", "D"), "A, C and D meet the memory limit, and C costs least among them."),
    ("For an application whose positive class is 1% of records, a majority baseline achieves 99% accuracy. All missed positives are expensive and the comparison requires measuring missed positives. What metric should be included?",
     "Positive-class recall", ("Overall accuracy alone", "Average feature count", "Number of trained parameters alone"), "Positive recall measures the fraction of actual positives caught."),
    ("Model A has 90% accuracy and 70 ms latency. B has 89% and 70 ms. C has 91% and 100 ms. D has 87% and 35 ms. Which model is Pareto-dominated by another, meaning the other is better on at least one metric and no worse on either?",
     "B", ("A", "C", "D"), "A beats B on accuracy with equal latency. Each other model trades at least one dimension."),
    ("A service processes 1,000 records daily. A machine model costs 0.01 credits per record with 50 costly misses per day. B costs 0.02 per record with 20 such misses. A miss costs one credit. Which minimizes the sum of inference and miss cost?",
     "B at 40 credits", ("A at 10 credits", "A at 40 credits", "B at 20 credits"), "A costs 10 + 50 = 60 credits. B costs 20 + 20 = 40 credits."),
    ("Inputs have changed since model selection, and both distributions and label prevalence might have shifted. What evidence is strongest for choosing between the two stored candidates today?",
     "Compare both using a recent, representative labeled slice and the same costs", ("Use old test accuracy alone", "Compare file sizes only", "Choose whichever trained longer"), "The recent slice tracks the deployment population and the common metric keeps the comparison controlled."),
])

add("x_model_serving_fastapi",
    "Follow the API contract before reasoning about model output.",
    "Separate startup resources, request validation, inference and response serialization.", [
    ("A FastAPI prediction handler accepts a validated body with a required numeric feature. An incoming body omits the feature. Where should this be detected?",
     "Request validation before the predictor runs", ("Inside the final model scores after prediction", "After the response was sent", "Only in the next training run"), "A required field belongs to the input schema, so invalid input can be rejected before inference."),
    ("Every worker should load a local model once when that worker starts. Where does the load belong in a FastAPI application?",
     "The application's startup lifespan handler", ("Inside every prediction request", "The client-side address bar", "Only inside JSON response formatting"), "A lifespan handler initializes per-process resources before serving requests."),
    ("An application declares GET /health and POST /predict. Without any other matching route, will GET or POST reach the prediction handler at /predict?",
     "POST only", ("GET only", "Both methods", "Neither method"), "The route matches both its path and the registered HTTP method."),
    ("A FastAPI validator accepts feature lengths from 2 through 4 inclusive. Request feature lists have lengths 1, 4, 3, 0 and 5. How many requests pass validation and reach the model?",
     "2", ("1", "3", "4"), "Lengths 4 and 3 fall within the inclusive range. The other requests are rejected."),
    ("A deployment starts three worker processes, each loading its own 500 MB model. Ignoring sharing and every other allocation, what total model allocation is required?",
     "1500 MB", ("500 MB", "1000 MB", "2000 MB"), "Three copies of 500 MB are resident under the stated assumptions."),
    ("A model endpoint returns score, predicted class and model revision. Consumers must be able to distinguish two deployments that serve different weights with identical routes. Which response element carries this information?",
     "The model revision", ("The route path alone", "The HTTP method alone", "The hostname length"), "A stable revision points to specific weights independently of the shape and path of the route."),
])

add("x_scikit_learn", "Identify when each component learns from data.",
    "Keep the training and evaluation rows separate and follow the operations in order.", [
    ("A pipeline contains StandardScaler followed by a classifier. Is it appropriate to fit the pipeline to the training split then call predict on test rows without refitting?",
     "Yes, the fitted training transformations are reused", ("No, always fit the scaler on test rows first", "No, fit the classifier on test labels before any prediction", "No, predictors can only use rows seen in training"), "The fitted transformer uses training statistics to transform later rows."),
    ("A workflow fits a scaler once on all rows before splitting for cross-validation. What change avoids validation leakage?",
     "Fit the scaler inside the cross-validation pipeline's training fold", ("Fit the scaler only on the validation fold", "Fit the scaler on both folds separately before comparison", "Fit a second scaler on the scores"), "Only the training-fold statistics should flow to the transformation applied to validation."),
    ("A training-only scaler uses mean 10 and standard deviation 2 for one feature. What is the scaled value of a test input equal to 13?",
     "1.5", ("6.5", "3", "−1.5"), "Apply (13 − 10)/2 using the stored training statistics."),
    ("A grid search explores two values for parameter p and three for q using four folds. Ignoring any refit of the final selected configuration, how many fits occur?",
     "24", ("9", "6", "20"), "Six configurations are each trained once per fold."),
    ("A grid search must prevent multiple visits by the same patient appearing in both training and validation. Which input must usefully be passed to a compatible group-aware splitter?",
     "Patient group identifiers", ("An unrelated random identifier for each visit", "The model's output predictions", "Feature names in alphabetical order"), "Visits from the same patient need the same group assignment."),
    ("A pipeline's categorical encoder is configured to ignore unknown categories. The test set has a category absent from training. In the encoded block for that feature, what does the usual dense one-hot representation become?",
     "All zeros", ("All ones", "A new fitted output column", "The closest category's existing one-hot vector"), "The encoder keeps its fitted output columns and none matches the unknown category."),
])

add("x_stemming_lemmatization", "Separate the token form, word class and canonical output.",
    "Apply the stated rule only to the matching token or part of speech.", [
    ("One normalizer removes common endings by a simple string rule and may output fragments. Another aims to return dictionary headwords using word form and context. Which is the second?",
     "A lemmatizer", ("A stemmer defined solely by that same deletion rule", "A sentence splitter", "A character frequency counter"), "Lemmatization seeks canonical vocabulary forms and can consider word class."),
    ("For a supplied dictionary, saw is a noun with lemma saw and a past-tense verb with lemma see. In 'I saw rain', which output belongs to the verb token?",
     "see", ("saw", "rain", "I"), "The pronoun plus verb construction uses the verb sense, whose lemma is given."),
    ("A toy stemmer strips the suffix 'ing' exactly once and applies no corrections. What does it do to 'hopping'?",
     "hopp", ("hop", "hope", "hopping"), "Removing the final three characters leaves the doubled consonant."),
    ("A toy lemmatizer maps 'went' to 'go' and 'goes' to 'go', and leaves all other tokens unchanged. How many occurrences of 'go' follow normalization of [went, goes, sit, go, gone]?",
     "3", ("2", "4", "5"), "The first two map to go and the fourth already is go."),
    ("A search indexes four tokens: shipping, ships, ship and shipped. A toy stemmer maps the first three to ship and leaves shipped unchanged. If queries are normalized identically, how many indexed tokens match query 'ships'?",
     "3", ("1", "2", "4"), "The query reduces to ship. Only the first three indexed tokens reduce to that form."),
    ("A lemmatizer maps 'better' to 'good' when tagged adjective and to 'well' when tagged adverb. It sees two adjective tokens, three adverb tokens and one already-normalized 'good'. How many total 'good' tokens does it produce?",
     "3", ("2", "5", "6"), "The two adjective cases map to good and the original good remains. The adverbs map to well."),
])


def percentage(numerator, denominator):
    return f"{float(Fraction(numerator, denominator) * 100):g}%"


def prefix_fit(lengths, budget):
    count = 0
    for length in lengths:
        if length > budget:
            break
        count += 1
        budget -= length
    return count


def qa_token_f1(prediction, reference):
    # The printed examples have no repeated tokens.
    shared = len(set(prediction.split()) & set(reference.split()))
    return Fraction(2 * shared, len(prediction.split()) + len(reference.split()))


def pareto_dominated(models):
    return [
        name
        for name, accuracy, latency in models
        if any(
            (other_accuracy >= accuracy and other_latency <= latency)
            and (other_accuracy > accuracy or other_latency < latency)
            for _, other_accuracy, other_latency in models
        )
    ]


def positions(vector):
    return "[" + ", ".join(map(str, vector)) + "]"


MODEL_KEYS = {
    "containers_docker": {
        3: ":".join(map(str, (9000, 8080))),
        4: f"{sum((2, 14, 3, 8)[2:])} seconds",
        5: 110 + 18,
    },
    "multimodal_models": {
        3: f"{min((160, 240, 320, 400), key=lambda time: abs(time - 270))} ms",
        5: Fraction(
            sum(gold == predicted for gold, predicted in zip(
                ((3, 5), (7, 2), (4, 1), (8, 6)),
                ((3, 5), (7, 7), (4, 1), (5, 6)), strict=True,
            )), 4,
        ),
        6: max(zip("JKLM", (1, 2, 4, 0), (4, 3, 0, 6), strict=True),
               key=lambda row: 2 * row[1] + row[2])[0],
    },
    "positional_encoding": {
        1: positions(a + b for a, b in zip((0, 2), (4, 1), strict=True)),
        3: {-1: 2, 0: 0, 1: -1}[5 - 6],
        5: (48 - 32) * 12,
    },
    "question_answering": {
        1: "The ferry leaves from Pier 4 at 09:30.".split(" from ")[1].split(" at ")[0],
        3: (
            "The model selected the wrong entity for the stated relation"
            if "Ruth" != "Ruth drew the plans. Omar approved the permit.".split(". ")[1].split()[0]
            else "The extraction uses the correct entity"
        ),
        5: qa_token_f1("arch bridge", "stone arch bridge"),
    },
    "retrieval_augmented_generation": {
        1: prefix_fit((80, 110, 70, 60), 240),
        3: int("Y" in ("X", "Y", "Z")[:2]),
        5: sum(Fraction(1, rank) if rank is not None else 0 for rank in (1, 5, 3, None)) / 4,
    },
    "x_ad_click_prediction": {
        1: percentage(18, 240),
        2: "R above S" if prod((Fraction("0.1"), 3)) > prod((Fraction("0.2"), 1)) else "S above R",
        4: f"{float(Fraction('0.15') - Fraction(40, 400)):+.2f}",
    },
    "x_agent_frameworks_langchain_llamaindex": {
        3: f"Only {('retrieval', 'reranking', 'synthesis')[:1][0]}",
        4: sum(chunks for doc, chunks in enumerate((1, 3, 2, 4, 5, 2), 1) if doc != 4),
        6: f"{max((130, 210)) + 30} ms",
    },
    "x_annotation_tools": {
        3: sum((52, 52, 7)),
        4: tuple(int((start + delta) * dimension) for start, delta, dimension in (
            (Fraction("0.2"), Fraction("0.3"), 500), (Fraction("0.5"), Fraction("0.4"), 200),
        )),
        6: sum(multiplier * tasks for multiplier, tasks in ((1, 12), (1, 32), (2, 6))),
    },
    "x_data_collection": {
        3: sum(initial - initial // lost for initial, lost in ((96, 4), (64, 2))),
        4: 10 * min(600 // 7, 500 // 3),
        6: sum(sampled / rate for sampled, rate in ((80, Fraction(1, 10)), (30, Fraction(1, 4)))),
    },
    "x_feature_importance": {
        3: f"{(76 - 68) / 100:.2f}",
        4: f"{(85 - sum((79, 82, 76)) / 3) / 100:.2f}",
        6: f"{((87 - 75) - ((87 - 83) + (87 - 84))) / 100:.2f}",
    },
    "x_image_classification": {
        2: max(zip((0.1, 0.6, 0.3), ("cat", "bird", "dog"), strict=True))[1],
        3: 2 * (40 // 10),
        4: percentage(9 + 3, 12 + 8),
        6: " and ".join(f"Top-{k} = {int('red' in ('blue', 'red', 'green')[:k])}" for k in (1, 2)),
    },
    "x_inference_optimization_vllm": {
        3: ceil(Fraction(33, 16)),
        4: f"{960 // 12} tokens per second",
        6: floor((18 - 10) / Fraction(3, 4)),
    },
    "x_instruction_tuning": {
        3: sum((8, 11, 5)),
        4: 24 * 2,
        6: (25 - 5) * (4 - 1),
    },
    "x_llm_evaluation_benchmarks": {
        1: int("stool".strip().lower() == " Stool ".strip().lower()),
        3: percentage(Fraction(4, 5) + Fraction(12, 20), 2),
        4: f"{percentage(25, 50)} coverage, {percentage(20, 25)} selective accuracy",
        6: percentage(sum(attempts > 0 for attempts in (2, 0, 1, 0, 2)), 5),
    },
    "x_model_choice": {
        1: max((score, name) for name, latency, score in (
            ("A", 100, 92), ("B", 70, 88), ("C", 60, 82), ("D", 85, 90),
        ) if latency < 80)[1],
        2: min((cost, name) for name, memory, cost in (
            ("A", 3, 5), ("B", 4.5, 3), ("C", 4, 4), ("D", 2, 6),
        ) if memory <= 4)[1],
        4: ", ".join(pareto_dominated((("A", 90, 70), ("B", 89, 70), ("C", 91, 100), ("D", 87, 35)))),
        5: "{1} at {0} credits".format(*min((1000 * cost + misses, name) for name, cost, misses in (
            ("A", Fraction(1, 100), 50), ("B", Fraction(2, 100), 20),
        ))),
    },
    "x_model_serving_fastapi": {
        3: " and ".join(method for method, path in (("GET", "/health"), ("POST", "/predict")) if path == "/predict") + " only",
        4: sum(2 <= length <= 4 for length in (1, 4, 3, 0, 5)),
        5: f"{sum(500 for _ in range(3))} MB",
    },
    "x_scikit_learn": {
        3: float(Fraction(13 - 10, 2)),
        4: prod((2, 3, 4)),
        6: "All zeros" if sum(int("new" == category) for category in ("A", "B", "C")) == 0 else "A nonzero indicator",
    },
    "x_stemming_lemmatization": {
        2: {("saw", "noun"): "saw", ("saw", "verb"): "see"}["saw", "verb"],
        3: "hopping".removesuffix("ing"),
        4: sum({"went": "go", "goes": "go"}.get(token, token) == "go" for token in ("went", "goes", "sit", "go", "gone")),
        5: sum({"shipping": "ship", "ships": "ship"}.get(token, token) == {"ships": "ship"}["ships"]
               for token in ("shipping", "ships", "ship", "shipped")),
        6: sum({("better", "adjective"): "good", ("better", "adverb"): "well"}.get((token, tag), token) == "good"
               for token, tag in ([("better", "adjective")] * 2 + [("better", "adverb")] * 3 + [("good", "adjective")])),
    },
}


def check_models():
    for skill, rows in MODEL_KEYS.items():
        for index, result in rows.items():
            expected = CASES[skill][index - 1][1]
            if str(result) != expected:
                raise ValueError(f"{skill}, row {index}: computed {result}, worked example gives {expected}")


check_models()
COMPUTED_CASES = {skill: frozenset(rows) for skill, rows in MODEL_KEYS.items()}
