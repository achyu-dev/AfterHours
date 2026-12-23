# AfterHours

AfterHours is a self-hosted personal assistant for planning your free time.
The goal is to help you find something you want to do, fit it into your day,
and adjust when your plans change. It's designed for one person running it
on their own computer or home server.

**Early development.** The repository has a project layout, contributor
guidance and privacy checks. There's no runnable app or demo yet.

## A movie night, from idea to plan

Here's the first experience we're building.

> What's a detective movie starring the guy who plays Iron Man?
> Can I watch it tonight?

1. AfterHours follows the cast credits from Iron Man to Robert Downey Jr.
   and suggests *Sherlock Holmes* (2009).
2. If you're free from 9:30 PM to midnight, it shows how the 128-minute
   film fits, ending at 11:38 PM.
3. You approve the plan before it goes on your calendar. If a 10 PM
   commitment comes up later, AfterHours suggests another time and asks
   before moving movie night.

## Run the privacy checks

With Git, uv and Python 3.14 installed, you can try the repository checks
without any accounts, API keys or personal data.

1. Clone the development branch and enter the project directory.

   ```sh
   git clone --branch dev https://github.com/achyu-dev/AfterHours.git
   cd AfterHours
   ```

2. Run the integration tests from the repository root.

   ```sh
   uv run --no-project --python 3.14 python -B -m unittest discover -s tests/integration -v
   ```

   The tests use synthetic paths to check which files Git ignores and
   which files it excludes from source archives.

See the [roadmap](https://github.com/achyu-dev/AfterHours/milestones)
for planned features and the [contributor guide](AGENTS.md) for how to
work on an issue and keep private data out of the repository.
