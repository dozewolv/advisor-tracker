# Importing the backlog into JIRA

`jira_import.csv` contains 55 issues: 7 epics, 20 user stories (each with acceptance criteria, requirement IDs and test IDs), 25 tasks and 3 bugs. Sprint membership is in the labels `sprint-1` … `sprint-6`, because JIRA's CSV importer only accepts numeric sprint IDs.

| Sprint | Goal | Matches course assignment |
|---|---|---|
| Sprint 1 | Requirements and backlog | Requirements / JIRA set-up |
| Sprint 2 | UML diagrams and JIRA reorganisation | UML Diagrams and Reorganize JIRA |
| Sprint 3 | Database | Veritabanı Yaratılması |
| Sprint 4 | Project skeleton, models, GitHub integration | GitHub Entegrasyonu ve Projenin Yaratılması |
| Sprint 5 | Features (CRUD) and business rules | CRUD operations |
| Sprint 6 | Testing and quality | Static testing, tests, bugs, UAT |

## Steps

1. Gear icon (top right) → **System** → **External system import** → **CSV**. Upload `jira_import.csv`, encoding UTF-8.
2. Choose the existing project **Advisor Tracker (SCRUM)**.
3. Map the fields: Issue id → *Issue Id*, Issue Type → *Issue Type*, Summary → *Summary*, Description → *Description*, Parent id → *Parent* (or *Parent Id*), Labels → *Labels*, Status → *Status*, Priority → *Priority*.
4. If asked to map values, map Status "Done" → *Done*, "To Do" → *To Do*, "In Progress" → *In Progress*.
5. **Begin import**. Download the log at the end and keep it.
6. Create the sprints in **Backlog** → **Create sprint** (6 times), named Sprint 1 … Sprint 6.
7. Move issues into sprints: **Filters** → **View all issues** → switch to **JQL** → `project = SCRUM AND labels = sprint-1` → **…** → **Bulk change** → select all → **Edit issues** → **Change Sprint** → Sprint 1. Repeat for each sprint.
8. Run the sprints in order with the real dates: **Start sprint**, then **Complete sprint**. Only one sprint can be active at a time. Sprint 6 stays active until the remaining tasks (GitHub link, UAT) are done.
