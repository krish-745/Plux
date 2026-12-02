"""Numeric scenario checks for selected cloud and systems units."""

from fractions import Fraction

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_v41_c04"
SKILLS = (
    "x_aws_ec2",
    "x_aws_sagemaker",
    "x_azure_ml",
    "x_bash_scripting",
    "x_batch_vs_real_time_inference",
    "x_browser_rendering",
    "x_caching_and_cdn_memcached",
)


def _build(skill, variant, level):
    scale = level + 1
    if skill == "x_aws_ec2":
        instances, hours, cents = 1 + scale, 2 + scale, 17 + 3 * scale
        total = instances * hours * cents
        checked = sum(cents for _ in range(instances) for _ in range(hours))
        prompt = (f"A hypothetical EC2 workload runs {instances} instances for {hours} hours. "
                  f"Each instance costs {cents} cents per hour. What is the total cost in cents?")
        work = f"There are {instances} × {hours} instance-hours at {cents} cents each."
        method, nudge, step = ("instance-hour multiplication; independent nested enumeration",
                               "Count all instance-hours, then multiply by the per-hour rate.",
                               "Enumerate the hours for each instance and add one rate per hour.")
    elif skill == "x_aws_sagemaker":
        jobs, minutes, rate = 2 + scale, 3 + scale, 2 + scale
        total = jobs * minutes * rate
        checked = sum(rate for _ in range(jobs) for _ in range(minutes))
        prompt = (f"A hypothetical SageMaker batch workload runs {jobs} jobs. Each job uses one worker "
                  f"for {minutes} minutes, billed at {rate} credits per worker-minute. How many credits are billed?")
        work = f"The workload uses {jobs} × {minutes} worker-minutes at {rate} credits each."
        method, nudge, step = ("worker-minute multiplication; independent job-minute enumeration",
                               "First total the worker-minutes across all jobs.",
                               "Add the rate once for every minute of every job.")
    elif skill == "x_azure_ml":
        nodes, hours, cents = 1 + scale, 4 + scale, 13 + 2 * scale
        total = nodes * hours * cents
        checked = sum(cents for _ in range(nodes) for _ in range(hours))
        prompt = (f"A hypothetical Azure ML training run uses {nodes} compute nodes for {hours} hours. "
                  f"The stated rate is {cents} cents per node-hour. What is the total in cents?")
        work = f"The run consumes {nodes} × {hours} node-hours."
        method, nudge, step = ("node-hour multiplication; independent node-hour enumeration",
                               "Multiply node count by duration to get node-hours.",
                               "Add the per-node-hour charge once for each node in each hour.")
    elif skill == "x_bash_scripting":
        files = [2 + scale, 1 + scale, 3 + scale, 2]
        total = sum(files)
        checked = sum(1 for file_index, lines in enumerate(files) for _ in range(lines)
                      if file_index < len(files))
        prompt = (f"A Bash command concatenates four text files and runs `wc -l`. Their line counts are "
                  f"{files}. How many lines does the command report?")
        work = f"Concatenation preserves all lines, so add the four file counts: {files}."
        method, nudge, step = ("sum of file line counts; independent line-by-line enumeration",
                               "`cat` adds the files' contents; it does not discard their lines.",
                               "Count each listed line across the four files once.")
    elif skill == "x_batch_vs_real_time_inference":
        requests, batch_size, seconds = 7 + scale, 2 + scale, 3 + scale
        batches = (requests + batch_size - 1) // batch_size
        total = batches * seconds
        checked = sum(seconds for start in range(0, requests, batch_size))
        prompt = (f"A batch inference job processes {requests} requests, at most {batch_size} per batch. "
                  f"Each batch takes {seconds} seconds, including its final partial batch. How many seconds does the job take?")
        work = f"The request count requires {batches} batches, including a possible partial last batch."
        method, nudge, step = ("ceiling batch count × duration; independent batch enumeration",
                               "The last batch still takes the stated time when it is not full.",
                               "Group requests in order into batches and count every batch's duration.")
    elif skill == "x_browser_rendering":
        width, height, ratio = 80 + 20 * scale, 45 + 10 * scale, 2
        total = width * ratio * height * ratio
        checked = sum(1 for _x in range(width * ratio) for _y in range(height * ratio))
        prompt = (f"A browser viewport is {width} CSS pixels wide and {height} CSS pixels high. "
                  f"At device-pixel ratio {ratio}, how many pixels are in the full-resolution backing bitmap?")
        work = f"Scale both dimensions by {ratio}, then multiply the backing width and height."
        method, nudge, step = ("scaled viewport area; independent backing-pixel enumeration",
                               "Device-pixel ratio scales width and height.",
                               "Enumerate every pixel in the scaled width-by-height backing bitmap.")
    else:
        requests = 19 + 10 * scale
        misses = 5 + 2 * scale
        hits = requests - misses
        total = Fraction(100 * hits, requests)
        checked_hits = sum(1 for request in range(requests) if request >= misses)
        checked = Fraction(100 * checked_hits, requests)
        prompt = (f"A Memcached trace contains {requests} lookups, of which {hits} are cache hits. "
                  "What is the hit rate as a percentage? Enter the exact percentage to four decimal places.")
        work = f"Divide {hits} hits by {requests} lookups and multiply by 100."
        method, nudge, step = ("hit-count ratio × 100; independent lookup enumeration",
                               "The hit rate is hits divided by all lookups.",
                               "Mark the stated number of lookups as hits and convert the fraction to a percentage.")

    if variant:
        prompt = prompt.replace("A hypothetical ", "In a hypothetical ").replace(
            "A Bash command", "In a Bash command").replace("A batch inference job", "In a batch inference job").replace(
            "A browser viewport", "In a browser viewport").replace(
            "A Memcached trace contains", "For a Memcached trace, there are")
    return Case(prompt, work, total, checked, method, nudge, step)


def _builder(skill, variant):
    return lambda rng, level: _build(skill, variant, level)


BUILDERS = {skill: _builder(skill, 0) for skill in SKILLS}
ALTERNATES = {skill: _builder(skill, 1) for skill in SKILLS}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
