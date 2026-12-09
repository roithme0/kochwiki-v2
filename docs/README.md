# Documentation

These docs contain only the essential guidance for getting started with the repository. The code is the main documentation and should explain its behavior through clear structure and readable implementation. Keep written guidance concise and avoid duplicating details already expressed in code to reduce documentation drift.

## What belongs where

| Location | Purpose | Include |
| --- | --- | --- |
| [decisions/](decisions/) | Why we chose an approach | A shared [ADR template](decisions/template.md) and one numbered record per significant architectural decision: context, decision, alternatives, and consequences. |
| [domains/](domains/) | What our language means | Glossaries for [foodstuffs](domains/foodstuffs.md) and [recipes](domains/recipes.md), including important distinctions and relationships. Include German UI terms where helpful. |
| [navigation.md](navigation.md) | How the current system fits together | Responsibilities, boundaries, code entry points, and representative flows. Link to relevant code and tests. |
| [Development](development/general.md) | How to work on the code | Local setup, running, testing, debugging, and contract generation. |
| [operation.md](operation.md) | How to run deployed environments | Deployment, configuration, migrations, monitoring, backup, recovery, and troubleshooting. |
