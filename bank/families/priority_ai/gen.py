"""Ten high-priority AI skills. Fixed, original cases with exact arithmetic keys.

Each case includes a worked answer and a separately calculated fixture key. Shuffling
the options reorders both the key and the explanations and never changes the case.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import comb
from random import Random

from bank.common import PARTS, check_spread, write_items

FAMILY = "priority_ai"
F = Fraction


@dataclass(frozen=True)
class Exercise:
    prompt: str
    computed: Fraction | int
    expected: str
    solution: str
    nudge: str
    step: str
    wrong: tuple[tuple[str, str], ...] = ()


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def rank_neighbours(query, samples, distance):
    return sorted(samples, key=lambda row: distance(query, row[0]))


def vote(query, samples, k):
    return sum(label for _, label in rank_neighbours(query, samples, lambda a, b: abs(a - b))[:k])


def knn():
    a = ((1, 0), (3, 1), (4, 1), (7, 0), (9, 0))
    b = ((2, 0), (5, 1), (8, 1), (12, 0), (15, 0))
    points = (((3, 0), 0), ((2, 2), 1), ((0, 4), 1))
    origin = (0, 0)
    l1 = rank_neighbours(origin, points, lambda x, y: sum(abs(a-b) for a, b in zip(x, y)))
    l2 = rank_neighbours(origin, points, lambda x, y: sum((a-b)**2 for a, b in zip(x, y)))
    return (
        Exercise("A k-nearest neighbours model compares points (2, 1) and (5, 3). What is their Manhattan distance?",
                 abs(2-5)+abs(1-3), "5", "The two absolute coordinate differences are 3 and 2, so their sum is 5.",
                 "Measure the two coordinate differences separately.", "For Manhattan distance, add the absolute differences."),
        Exercise("A k-nearest neighbours model compares (1, 4) and (4, 8). What is their squared Euclidean distance?",
                 (1-4)**2+(4-8)**2, "25", "The coordinate differences have magnitudes 3 and 4. Their squares sum to 9 + 16 = 25.",
                 "Square before adding.", "Use the sum of squared coordinate differences and leave the square root out.",
                 (("7", "Adds the absolute differences instead."), ("5", "Takes the square root."), ("49", "Squares the sum of the coordinate differences."))),
        Exercise("One-dimensional training points are (position, label) = (1,0), (3,1), (4,1), (7,0), (9,0). At position 5, what class does ordinary 3-nearest-neighbours predict?",
                 int(vote(5, a, 3) >= 2), "1", "The three nearest positions are 4, 3 and 7. Their labels are 1, 1 and 0, so class 1 wins.",
                 "Only the closest three points vote.", "Sort by absolute distance from 5 and take the majority label among the first three."),
        Exercise("Training points are (position, label) = (2,0), (5,1), (8,1), (12,0), (15,0). At position 7, use absolute distance. How many class-1 votes disappear when k changes from 5 to 1?",
                 vote(7, b, 5)-vote(7, b, 1), "1", "Both 5 and 8 vote for class 1 at k = 5. Position 8 is the sole neighbour at k = 1, so one positive vote disappears.",
                 "Count votes in each neighbourhood.", "The larger neighbourhood includes every position. The single nearest point contributes one label."),
        Exercise("Three 1-nearest-neighbours candidates are (3,0) with label 0, (2,2) with label 1, and (0,4) with label 1. At query (0,0), add the predicted labels using Manhattan and Euclidean distance.",
                 l1[0][1]+l2[0][1], "1", "Manhattan distances are 3, 4 and 4, so the first candidate wins. Squared Euclidean distances are 9, 8 and 16, so the second wins. The label sum is 0 + 1.",
                 "Rank the points twice.", "Compare Manhattan sums first. For the second ranking, squared Euclidean distances preserve the order."),
        Exercise("The three neighbours at distances 1, 2 and 3 have labels 0, 1 and 1. Voting weights are 1/distance. What is the fraction of total voting weight assigned to class 1?",
                 (F(1,2)+F(1,3))/(1+F(1,2)+F(1,3)), "5/11", "Class 1 has weight 1/2 + 1/3 = 5/6. Dividing by the total 11/6 gives 5/11.",
                 "The closest vote carries the most weight.", "Add the two reciprocal distances for class 1. Divide by the sum of all three reciprocals."),
    )


def naive_bayes():
    return (
        Exercise("For one class in Bernoulli naive Bayes, the class prior is 1/2 and the chance of seeing token X given that class is 1/4. What unnormalised score does this class get when X is present?",
                 F(1,2)*F(1,4), "1/8", "The unnormalised joint score is the prior times the conditional chance, or 1/2 × 1/4 = 1/8.",
                 "Score the prior and the observation together.", "Multiply the prior by the likelihood of seeing X given the class."),
        Exercise("Given class A, tokens X and Y have present probabilities 1/3 and 1/2. The naive Bayes independence assumption holds within A. What is the chance both are present given A?",
                 F(1,3)*F(1,2), "1/6", "Conditional independence allows the product 1/3 × 1/2 = 1/6.",
                 "Apply independence within the stated class.", "Multiply the two conditional probabilities.",
                 (("5/6", "Adds the conditional probabilities."), ("1/2", "Keeps only the chance of Y."), ("2/3", "Uses the complement of one probability."))),
        Exercise("For an observation, the unnormalised naive Bayes scores for classes A and B are 3/20 and 1/20. What is the posterior probability of A?",
                 F(3,20)/(F(3,20)+F(1,20)), "3/4", "The total score is 4/20. Dividing the score for A by that total gives 3/4.",
                 "The posterior probabilities must add to one.", "Divide A's unnormalised score by the sum across both classes."),
        Exercise("A naive Bayes model has prior odds A:B of 2:1. The likelihood of the observation under A is 1/5 and under B is 2/5. What are the posterior odds A:B, as a single ratio A divided by B?",
                 2*F(1,5)/F(2,5), "1", "The likelihood ratio A:B is 1/2. Multiplying by prior odds of 2 gives posterior odds of 1.",
                 "Prior odds are adjusted by a likelihood ratio.", "Divide A's likelihood by B's likelihood and multiply by the given prior odds."),
        Exercise("A Bernoulli naive Bayes class has 6 training records. Token X appears in zero, and token Y appears in three. Apply add-one smoothing separately to each binary token. What is the likelihood of X present and Y absent given this class?",
                 F(0+1,6+2)*F((6-3)+1,6+2), "1/16", "After smoothing, X present has probability 1/8 and Y absent has probability 4/8. Their product is 1/16.",
                 "There are two states for every token.", "Add one for the selected state and two to the record count. Use the absent count for Y."),
        Exercise("The prior probabilities for classes A and B are 3/5 and 2/5. With X present and Y absent, the class-conditional state probabilities are (1/2, 1/3) for A and (3/4, 1/2) for B. Under Bernoulli naive Bayes, what posterior probability does class B receive?",
                 (F(2,5)*F(3,4)*F(1,2))/(F(3,5)*F(1,2)*F(1,3)+F(2,5)*F(3,4)*F(1,2)), "3/5",
                 "The scores are 1/10 for A and 3/20 for B. Normalising B by the total of 1/4 gives 3/5.",
                 "Build a separate joint score for each class.", "Multiply each prior by that class's two state probabilities. Then normalise across classes."),
    )


def logistic():
    return (
        Exercise("A binary logistic model uses logit z = 3x − 4. What is z at x = 2?",
                 3*2-4, "2", "Substitution gives z = 3(2) − 4 = 2.",
                 "The logit is the linear score.", "Substitute x into the formula for z.",
                 (("6", "Omits the intercept."), ("−2", "Reverses the sign of the score."), ("10", "Adds the intercept's magnitude."))),
        Exercise("A logistic classifier assigns label 1 if its probability is at least 1/2. Its logit is −3. What label does it predict?",
                 int(-3 >= 0), "0", "A logit of 0 corresponds to 1/2. The sigmoid is increasing, so the negative logit produces class 0.",
                 "Find the logit where the two classes are equally likely.", "Compare the supplied logit with zero."),
        Exercise("A logistic classifier has positive-class odds of 3 to 2. What positive-class probability does that imply?",
                 F(3,3+2), "3/5", "Odds compare positive to negative mass, so the positive fraction of total mass is 3/(3+2) = 3/5.",
                 "The denominator of probability is total mass.", "Add the odds parts to get total mass and divide the positive part by it."),
        Exercise("A logistic classifier uses z = −2 + 3x₁ − x₂. What is the change in its log-odds when x₁ grows by 2 and x₂ grows by 1?",
                 3*2-1, "5", "The intercept cancels from the difference. The changes contribute 3×2 and −1×1, for a net change of 5.",
                 "The intercept is the same in both scores.", "Multiply each feature change by its coefficient, then add the contributions."),
        Exercise("A logistic classifier begins with positive odds of 2:5. A change in one feature doubles those odds and a change in a second feature multiplies them by 3. What probability does the updated logistic model assign to the positive class?",
                 (F(2,5)*2*3)/(1+F(2,5)*2*3), "12/17",
                 "The two multipliers yield odds of 12:5. The updated positive mass is 12 out of 17, so the probability is 12/17.",
                 "Apply both changes to the odds.", "Convert the updated odds ratio r to probability with r/(1+r)."),
        Exercise("For logistic logit z = −3 + 2x₁ − x₂, the classifier predicts 1 at a probability of at least 1/2. Fix x₂ = 2. What is the smallest integer x₁ in 0 through 10 that predicts 1?",
                 next(x for x in range(11) if -3+2*x-2 >= 0), "3",
                 "The boundary is −5+2x₁ ≥ 0. Thus x₁ must be at least 5/2, and the first qualifying integer is 3.",
                 "Convert the probability boundary to a logit boundary.", "Solve the resulting linear inequality with x₂ fixed, then check the first integer that satisfies it."),
    )


def dropout():
    return (
        Exercise("A training layer has 20 activations. Each is independently dropped with probability 1/4. What is the expected number of dropped activations?",
                 20*F(1,4), "5", "Sum the 20 dropout probabilities to get 20/4 = 5.",
                 "Use expectation for each activation.", "Each activation contributes its own dropout probability to the expected count."),
        Exercise("In inverted dropout the keep probability is 3/4. One activation has value 6 and survives the mask. What value does it contribute during training?",
                 6/F(3,4), "8", "A retained activation is divided by the keep probability. Here 6/(3/4) = 8.",
                 "Inverted dropout scales retained activations.", "Divide by the probability of keeping that unit.",
                 (("6", "Applies no training-time scaling."), ("9/2", "Multiplies by the keep probability."), ("24", "Uses the dropout probability as divisor."))),
        Exercise("In inverted dropout, activations (4, 1, 5) use shared keep probability 1/2. The realised mask is (1,0,1), where 1 means kept. What is the sum of scaled retained activations?",
                 dot((4,1,5),(1,0,1))/F(1,2), "18",
                 "The retained values are 4 and 5, summing to 9. Scaling by 1/(1/2) yields 18.",
                 "Select activations with a mask value of one.", "Sum the kept values and scale by the inverse keep probability."),
        Exercise("An activation is 9 before inverted dropout. It is kept with probability 1/3. What is the expected training-time activation after masking and scaling?",
                 F(1,3)*(9/F(1,3)), "9", "The two possible outputs are 27 with probability 1/3 and 0 with probability 2/3. Their weighted mean is 9.",
                 "Average the two possible output values.", "Multiply the scaled kept value by its probability and add the zero outcome."),
        Exercise("Four independent units have keep probability 1/2. What is the probability that inverted dropout retains exactly two of them?",
                 comb(4,2)*F(1,2)**4, "3/8", "Six masks keep two of the four units. Each of the sixteen possible masks has probability 1/16, giving 6/16 = 3/8.",
                 "Several masks produce the same retained count.", "Choose the two retained positions, then multiply by the probability of any such mask."),
        Exercise("Two independent inverted-dropout activations have pre-mask values 2 and 3, each with keep probability 1/2. What is the variance of their summed training-time output?",
                 (2**2+3**2)*(1/F(1,2)-1), "13",
                 "The four equally probable sums are 0, 4, 6 and 10. Their mean is 5 and their mean square is 38, so the variance is 38−25 = 13.",
                 "Independent variances add.", "Either compute the distribution of the sum, or add the variance from each two-outcome activation."),
    )


def stopped_epoch(losses, patience, delta=0):
    best = float("inf")
    best_epoch = 0
    stale = 0
    for epoch, loss in enumerate(losses, 1):
        if best-loss > delta:
            best = loss
            best_epoch = epoch
            stale = 0
        else:
            stale += 1
            if stale == patience:
                return epoch, best_epoch
    return 0, best_epoch


def early_stopping():
    return (
        Exercise("Validation losses at epochs 1–4 are 9, 6, 7 and 8. Which epoch's checkpoint minimises validation loss?",
                 stopped_epoch((9,6,7,8),9)[1], "2", "Epoch 2 has loss 6, the smallest of the four.",
                 "Use the validation losses.", "Find the minimum and return its one-based epoch number.",
                 (("1", "Selects the first loss."), ("3", "Continues after validation worsens."), ("4", "Selects the last available checkpoint."))),
        Exercise("Training losses at epochs 1–3 are 8, 5, 3. Validation losses are 9, 4, 7. Which epoch should the early-stopping checkpoint use if the smallest validation loss wins?",
                 stopped_epoch((9,4,7),9)[1], "2", "Epoch 3 has the lowest training loss. Epoch 2 has the lowest validation loss, at 4, so it supplies the checkpoint.",
                 "Checkpoint scoring uses the held-out split.", "Find the minimum validation loss and use its epoch."),
        Exercise("Validation losses are 9, 7, 6, 7, 7, 8. Start with epoch 1 as best and reset the counter only for a strictly lower loss. With patience 2, halt at the second consecutive epoch without improvement. At which epoch does training halt?",
                 stopped_epoch((9,7,6,7,7,8),2)[0], "5",
                 "Epoch 3 sets the best loss to 6. Epochs 4 and 5 fail to beat it, so training halts at 5.",
                 "Patience counts consecutive failures.", "Mark every new low and reset the counter there. Stop once the counter reaches two."),
        Exercise("Validation losses are 10, 8, 8, 7, 8, 9. A strict improvement resets patience. Halt at the second consecutive epoch with no improvement, then restore the best checkpoint. Which epoch is restored?",
                 stopped_epoch((10,8,8,7,8,9),2)[1], "4",
                 "Epoch 3 ties epoch 2 and counts as one failure. Epoch 4 improves and resets patience. Epochs 5 and 6 trigger the stop, restoring epoch 4.",
                 "Stopping epoch and restored checkpoint can differ.", "Track both the last strict improvement and the count since it."),
        Exercise("Validation losses are 30, 25, 23, 22, 21, 20, 20. The first epoch counts as best. An improvement must beat the qualifying best by strictly more than 2. Halt after 2 consecutive nonimprovements. Which epoch halts training?",
                 stopped_epoch((30,25,23,22,21,20,20),2,2)[0], "6",
                 "Epoch 3 improves by exactly 2 and fails the strict threshold. Epoch 4 improves by 3 and resets patience. Epochs 5 and 6 then fail consecutively, halting at 6.",
                 "Compare with the last qualifying best.", "A loss reduction equal to the threshold counts as no improvement."),
        Exercise("Validation losses are 50, 46, 44, 42, 40, 39, 38, 37. The first loss is best. Each qualifying loss must drop strictly more than 3 below the current best. With patience 2, which epoch's checkpoint is restored when training stops?",
                 stopped_epoch((50,46,44,42,40,39,38,37),2,3)[1], "4",
                 "Epoch 2 improves by 4. Epoch 3 falls short. Epoch 4 improves by 4 relative to epoch 2. Epochs 5 and 6 each fall short of a strict improvement by more than 3, so epoch 4 is restored.",
                 "Retain only qualifying minima.", "Update the best epoch and reset patience together. At the halt, return the saved epoch."),
    )


def pca():
    a = (F(3,5), F(4,5))
    b = (F(4,5), -F(3,5))
    centered = (5, 0)
    scores = dot(a, centered), dot(b, centered)
    return (
        Exercise("PCA eigenvalues are 5, 3 and 2. What fraction of total variance does the first principal component explain?",
                 F(5,sum((5,3,2))), "1/2", "The total eigenvalue sum is 10, so the first component explains 5/10 = 1/2.",
                 "Eigenvalues give variance along each axis.", "Divide the largest eigenvalue by the sum of all eigenvalues.",
                 (("1/3", "Treats the variance as evenly spread."), ("5/8", "Leaves out the third eigenvalue."), ("1/5", "Uses the smallest eigenvalue."))),
        Exercise("A PCA model's training mean is (4,2). The first principal axis is the unit vector (0,1). What is the centered first-component score of point (9,7)?",
                 dot((9-4,7-2),(0,1)), "5", "Centering gives (5,5). The dot product with (0,1) retains the second coordinate, 5.",
                 "Center the point before projecting.", "Subtract both mean coordinates and take the dot product with the principal axis."),
        Exercise("A PCA model has eigenvalues 8, 5, 4, 2 and 1. What is the minimum number of leading components that together explain at least 80% of the total variance?",
                 next(k for k in range(1,6) if F(sum((8,5,4,2,1)[:k]),20) >= F(4,5)), "3",
                 "The leading two explain 13/20, below 80%. Three explain 17/20, so three components suffice.",
                 "Track cumulative explained variance.", "Find the first leading-eigenvalue sum that reaches 80% of the total."),
        Exercise("After centering, a point is (5,10). Its first PCA axis is the unit vector (3/5,4/5). What score does PCA give the point along that axis?",
                 dot((5,10),a), "11", "The component score is 5(3/5)+10(4/5) = 3+8 = 11.",
                 "The axis is already normalised.", "Take the dot product of the centered point and the unit axis."),
        Exercise("For a centered point (5,0), PCA keeps only the unit axis (3/5,4/5). What is the squared Euclidean reconstruction error in the original two coordinates?",
                 dot(centered,centered)-scores[0]**2, "16",
                 "The score is 3, giving reconstruction (9/5,12/5). The residual is (16/5,−12/5), whose squared length is 16.",
                 "Reconstruct the point from the one kept score.", "Project onto the retained axis. Compare that reconstruction with the original centered vector."),
        Exercise("The training mean in a two-variable PCA model is (2,3). The first unit axis is (4/5,−3/5). Keeping only this axis, what is the first coordinate of the reconstructed point for observation (7,3), after adding the mean back?",
                 2+scores[1]*b[0], "26/5", "The centered point is (5,0) and its score is 4. Its first reconstructed centered value is 16/5. Adding the first mean of 2 yields 26/5.",
                 "Reconstruction needs the training mean.", "Center, project to the retained score, multiply by the axis and add the mean coordinates."),
    )


def boosting():
    return (
        Exercise("A gradient boosting regressor predicts 4 for a target of 9. Using squared loss, what residual does the next learner fit for this example?",
                 9-4, "5", "The squared-loss residual is target minus current prediction, 9−4 = 5.",
                 "Measure how far the prediction is below the target.", "Subtract the current prediction from the observed target.",
                 (("-5", "Reverses the subtraction order."), ("4", "Uses the current prediction as the residual."), ("25", "Squares the residual instead."))),
        Exercise("A gradient boosting regressor starts at 10. The next learner predicts a correction of −4 for one point, and the learning rate is 1/2. What is the updated prediction?",
                 10+F(1,2)*(-4), "8", "Add half of −4 to 10. The updated prediction is 8.",
                 "Apply the learning rate to the correction.", "Scale the new learner output and add it to the old prediction."),
        Exercise("A boosted classifier uses binary labels −1 and +1. Three weak learners predict (+1,−1,+1) with weights (2,5,1). What is the weighted vote score before taking the sign?",
                 dot((1,-1,1),(2,5,1)), "-2", "The weighted vote sum is 2−5+1 = −2. The single heavily weighted negative vote wins.",
                 "Each vote has different influence.", "Multiply each label by its learner weight, then sum the signed products."),
        Exercise("Four training examples have equal weights. For an AdaBoost update, the rules for this round multiply the one misclassified weight by 3 and leave the other three weights unchanged, then renormalise. What weight does the misclassified example now have?",
                 3*F(1,4)/(3*F(1,4)+3*F(1,4)), "1/2",
                 "The adjusted weights are proportional to 3,1,1,1. The misclassified example therefore receives 3/6 = 1/2.",
                 "Normalise after reweighting.", "Add the four modified weights and divide the misclassified weight by that total."),
        Exercise("A squared-loss gradient boosting model predicts 2 for target 10, with learning rate 1/2. For each of two rounds, assume the new weak learner predicts the current residual exactly at this point. What residual remains after both updates?",
                 (10-2)*(1-F(1,2))**2, "2",
                 "The initial residual is 8. The first update adds 4 and leaves residual 4. The second adds 2 and leaves residual 2.",
                 "The second learner sees the residual after the first update.", "On each round, reduce the current residual by half of its current value."),
        Exercise("Four examples have weights (1/10,2/10,3/10,4/10). The first AdaBoost learner misclassifies examples 1 and 3. For this round, multiply mistaken weights by 2 and leave the others unchanged, then renormalise. What weighted error will the next learner have if it misclassifies examples 2 and 3?",
                 (F(2,10)+2*F(3,10))/(2*F(1,10)+F(2,10)+2*F(3,10)+F(4,10)), "4/7",
                 "Before normalising, weights are (2,2,6,4)/10. The total is 14/10. The next learner's mistakes weigh (2+6)/14 = 4/7.",
                 "The second learner is judged with the updated weights.", "Double the first learner's mistake weights, renormalise, then sum the second learner's mistake weights."),
    )


def embeddings():
    return (
        Exercise("In a matrix factorisation recommender, a user vector is (2,1) and an item vector is (3,4). What score does their inner product produce?",
                 dot((2,1),(3,4)), "10", "The score is the sum 2×3 + 1×4 = 10.",
                 "Pair corresponding coordinates.", "Multiply the two pairs of latent coordinates and add the products.",
                 (("6", "Keeps only the first latent factor."), ("4", "Keeps only the second latent factor."), ("21", "Multiplies the sums of both vectors."))),
        Exercise("A matrix-factorisation model gives a dot-product score of 3, a global bias of 2, a user bias of −1, and an item bias of 1/2. What is the final predicted rating?",
                 3+2-1+F(1,2), "9/2", "The baseline terms total 2−1+1/2. Adding the latent score gives 9/2.",
                 "The latent score and all bias terms contribute.", "Add the global, user and item biases to the dot-product score."),
        Exercise("A factor model uses user factors (1,2), item A factors (2,0) and item B factors (0,2). By how much does the latent score for B exceed the latent score for A?",
                 dot((1,2),(0,2))-dot((1,2),(2,0)), "2",
                 "The A score is 2 and the B score is 4. Their difference is 2.",
                 "Calculate both scores with the same user vector.", "Take two inner products and subtract the A score from the B score."),
        Exercise("Two ratings observed from a matrix-factorisation model are 4 and 1. The corresponding predicted scores are 2 and 2. What is the squared-error sum on the two observed entries?",
                 dot((4-2,1-2),(4-2,1-2)), "5",
                 "The two residuals are 2 and −1. Squaring and summing gives 4+1 = 5.",
                 "Score only entries with observed ratings.", "Square each observed-minus-predicted difference and add the two squares."),
        Exercise("A model has global bias 3 and user bias 1/2. For user vector (2,−1), item A has factors (1,1) and bias 1, while item B has factors (0,−2) and bias −1/2. What is predicted rating A minus predicted rating B?",
                 dot((2,-1),(1,1))+1-(dot((2,-1),(0,-2))-F(1,2)), "1/2",
                 "A's latent score plus item bias is 1+1 = 2. B's is 2−1/2 = 3/2. The global and user terms cancel, leaving 1/2.",
                 "Some biases are common to both scores.", "Compare the dot products and item biases after canceling global and user terms."),
        Exercise("A recommender models a user's rating as dot((a,b), item factors), with zero biases. The user rates item (1,1) as 5 and item (1,−1) as 1. Under the exact fitted factors, what score does the model give item (2,1)?",
                 dot((F(5+1,2),F(5-1,2)),(2,1)), "8",
                 "The observed equations are a+b=5 and a−b=1. They give a=3 and b=2. The new dot product is 2(3)+2=8.",
                 "Each observed rating gives a linear equation.", "Recover the two user coordinates from the two item equations before scoring the third item."),
    )


def selection():
    return (
        Exercise("A feature filter removes every feature with training variance below 2. Variances of four features are 0, 1, 2 and 4. How many features remain?",
                 sum(v >= 2 for v in (0,1,2,4)), "2", "Variances 2 and 4 meet the threshold. Only the 0 and 1 features are removed.",
                 "Check how the rule handles equality.", "Count each variance that is at least 2.",
                 (("1", "Uses a strict retention threshold."), ("3", "Keeps the variance-1 feature."), ("4", "Keeps every feature."))),
        Exercise("A fitted L1-regularised classifier has six feature coefficients (0,−2,0,1,0,3). Its embedded selector retains features with nonzero coefficients. How many features does it retain?",
                 sum(coef != 0 for coef in (0,-2,0,1,0,3)), "3", "The nonzero coefficients are −2,1,3. Negative coefficients count too, so three features survive.",
                 "A nonzero coefficient can be negative.", "Count every coefficient whose value differs from zero."),
        Exercise("A wrapper selector records held-out scores in whole points. The empty set scores 62. Adding feature A gives 65 points, B gives 71 points, and C gives 69 points. What is the improvement from the best single-feature addition?",
                 max((65,71,69))-62, "9", "The best addition is B at 71 points. Compared with the empty set, that is an improvement of 9.",
                 "Choose by the recorded held-out score.", "Compare the three candidates and subtract the baseline from the best score."),
        Exercise("A univariate filter sorts features by larger score first and breaks ties by lower feature ID. Scores for IDs 1,2,3,4,5 are 3,4,4,2,1. Which feature ID is the last retained if exactly two features are selected?",
                 sorted(enumerate((3,4,4,2,1),1),key=lambda pair:(-pair[1],pair[0]))[1][0], "3",
                 "IDs 2 and 3 tie at score 4. The smaller ID comes first, so ID 3 fills the second slot.",
                 "Maximise the score first. Resolve tied scores by ID.", "Sort candidates using both rules and take the second listed feature."),
        Exercise("A forward wrapper starts with no features. Single-feature validation scores for A, B and C are 80, 77 and 78. The pair scores are AB=81, AC=82 and BC=90. It greedily adds the feature giving the highest score from the current set, stopping after two additions. How many points below the globally best pair does it end?",
                 max((81,82,90))-max((81,82)), "8",
                 "The wrapper chooses A first. It can then reach only AB or AC, and chooses AC at 82. The best pair overall is BC at 90, giving a gap of 8 points.",
                 "Greedy forward selection does not replace its first choice.", "Find the highest scoring singleton. Compare its two reachable pairs with all possible pairs."),
        Exercise("For a wrapper selector, compare candidates with adjusted validation score equal to raw score minus 2 points per retained feature. Size 0 scores 60, size 1 scores 70, size 2 scores 74, size 3 scores 75, and size 4 scores 78. Choose the smallest subset in case of an adjusted-score tie. What size wins?",
                 max(enumerate((60,70,74,75,78)),key=lambda r:(r[1]-2*r[0],-r[0]))[0], "2",
                 "Adjusted scores are 60,68,70,69,70. Sizes 2 and 4 tie at 70, so the smaller size 2 wins.",
                 "The largest raw score can lose after the penalty.", "Apply the feature-count penalty to each score. Break adjusted-score ties using the smaller count."),
    )


def exact_matches(gold, predictions):
    return len(set(gold) & set(predictions))


def named_entities():
    gold = ((1,2,"ORG"),(4,4,"LOC"),(6,6,"PER"))
    predicted = ((1,2,"ORG"),(4,4,"PER"),(6,7,"PER"),(9,9,"LOC"))
    a_gold = ((1,1,"PER"),(3,4,"ORG"))
    a_pred = ((1,1,"PER"),(3,4,"ORG"),(7,7,"LOC"))
    b_gold = ((2,2,"LOC"),(5,5,"PER"),(7,8,"ORG"))
    b_pred = ((2,2,"LOC"),(7,8,"PER"))
    correct = exact_matches(a_gold,a_pred)+exact_matches(b_gold,b_pred)
    return (
        Exercise("A named-entity tagger labels five consecutive tokens B-ORG, I-ORG, O, B-PER, O. In BIO tagging, B starts an entity and I continues the entity. How many entity mentions are predicted?",
                 sum(tag.startswith("B-") for tag in ("B-ORG","I-ORG","O","B-PER","O")), "2",
                 "The first two tokens form one organisation mention. The fourth token starts a separate person mention.",
                 "Count entity starts.", "A B tag starts a new span. An I tag extends the preceding span.",
                 (("1", "Drops one of the two new mentions."), ("3", "Counts the continuation as a new mention."), ("5", "Counts outside tokens as mentions."))),
        Exercise("Two predicted named-entity mentions are (tokens 2–3, ORG) and (token 5, LOC). The gold mentions are (tokens 2–3, ORG) and (token 5, PER). What number of mentions match exactly in both boundary and type?",
                 exact_matches(((2,3,"ORG"),(5,5,"PER")),((2,3,"ORG"),(5,5,"LOC"))), "1",
                 "The ORG mention matches the gold boundary and type. The second span has a different type, so only one mention earns credit.",
                 "Both the span and label must agree.", "Compare start, end and type for each predicted mention."),
        Exercise("Gold named-entity mentions are (1–2, ORG), (4, LOC), and (6, PER). Predicted mentions are (1–2, ORG), (4, PER), (6–7, PER), and (9, LOC). With exact boundary and type matching, what is precision?",
                 F(exact_matches(gold,predicted),len(predicted)), "1/4",
                 "Only the ORG mention matches exactly. One match out of four predictions gives precision 1/4.",
                 "Precision divides by the number of predictions.", "Match span and type. Use the number of predicted mentions as the denominator."),
        Exercise("A named-entity tagger predicts two out of five gold mentions with exact span and type. It also predicts three spurious mentions. What is its exact-match recall?",
                 F(2,5), "2/5", "Recall is gold mentions recovered divided by the total gold mentions. Here it is 2/5.",
                 "Recall asks how much of the gold set was recovered.", "Ignore the spurious predictions in the recall denominator and count gold mentions."),
        Exercise("For sentence 1, gold entity spans are (1, PER) and (3–4, ORG), while predictions add (7, LOC) to both correct mentions. For sentence 2, gold spans are (2, LOC), (5, PER) and (7–8, ORG), while predictions are (2, LOC) and (7–8, PER). Using exact span and type, what is corpus micro-F1?",
                 F(2*correct,len(a_gold)+len(b_gold)+len(a_pred)+len(b_pred)), "3/5",
                 "The two sentences give 3 matches, 5 predictions, and 5 gold mentions. Micro-F1 = 2×3/(5+5) = 3/5.",
                 "Pool matches and errors across sentences first.", "Count exact matches, gold mentions and predicted mentions across both sentences. Use 2×matches/(gold+predictions)."),
        Exercise("A named-entity system predicts (1–2, ORG), (4, PER), (6, LOC) and (9, ORG). The gold set is (1–2, ORG), (4, LOC) and (6–7, LOC). If scoring relaxes the type requirement but still demands exact token boundaries, by how much does F1 rise?",
                 F(2*(exact_matches(((1,2),(4,4),(6,7)),((1,2),(4,4),(6,6),(9,9)))-1),7), "2/7",
                 "Strict scoring matches only the first mention. Relaxing types also matches token 4. Token 6 still differs in extent. F1 increases from 2/7 to 4/7, a rise of 2/7.",
                 "Relaxing the type rule still leaves boundary errors.", "Count matches before and after ignoring type. Each extra match contributes 2/(gold+predictions) to F1."),
    )


BUILDERS = {
    "knn": knn,
    "naive_bayes_ai": naive_bayes,
    "da_logistic_classification": logistic,
    "dropout": dropout,
    "early_stopping": early_stopping,
    "pca": pca,
    "boosting": boosting,
    "matrix_factorization_embeddings": embeddings,
    "feature_selection_methods": selection,
    "nlp_named_entity_recognition": named_entities,
}
DIFFICULTY = ((2,1,1,2), (2,1,1,2), (2,2,2,2), (2,2,2,2), (3,3,3,3), (3,3,3,3))


def generate(seed=0):
    rng = Random(seed)
    items = []
    for skill, builder in BUILDERS.items():
        cases = builder()
        for index, (case, ratings) in enumerate(zip(cases, DIFFICULTY, strict=True), 1):
            if case.computed != F(case.expected):
                raise ValueError(f"Independent key disagrees for {skill} exercise {index}")
            item = {
                "id": f"g_{FAMILY}_{skill}_{index:02}",
                "family": FAMILY,
                "format": "numeric",
                "question_text": case.prompt,
                "answer": str(case.computed),
                "answer_value": float(case.computed),
                "tolerance": 1e-6,
                "solution": case.solution,
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": dict(zip(PARTS, ratings, strict=True)),
                "difficulty_raw": sum(ratings),
                "checked_by": "exact calculation vs independently worked example",
            }
            if case.wrong:
                options = [(str(case.computed), ""), *case.wrong]
                rng.shuffle(options)
                item.update({"format": "mcq", "options": [value for value, _ in options],
                             "distractor_reasons": [reason for _, reason in options],
                             "answer": "ABCD"[next(i for i, (_, reason) in enumerate(options) if not reason)]})
                del item["answer_value"]
                del item["tolerance"]
            items.append(item)
    errors = check_spread(items)
    if errors:
        raise ValueError(f"{FAMILY}: {errors}")
    return sorted(items, key=lambda item: item["id"])


if __name__ == "__main__":
    write_items(FAMILY, generate())
