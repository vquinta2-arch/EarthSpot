**Archive!!**

Website Planning:
- Main page (What/How/Who) General Information
- Second page: Model walkthrough and detailed overview
- Third page: Interactive web interface for the user and model interaction
Needs:
- Must be able to interact with model (Upload image straight for model use)
- Image must be deleted after usage
- Easy and clear interface. Must not make user confused.
- Intuitive use
- Additional information such as displaying 1, 2 or three choices of where it's based on the model guessing
- Initial Structure:
- Main page
- Web interface page -> Maybe structured with windows for user/model. Also, would like to include flags for all countries that can be guessed (depends on the dataset, but will be addressed). Also, possible legend?

Weekly Meeting Minutes - Vinny&Ethan
Project: EarthSpot
Meeting #05 | Week 05 | Date 2026-09-24
Time: 09:30am - 10:00am (30 minutes)
Location: In Person
Facilitator: Vinny
Note-taker: Ethan
Attendance
- Present: Vinny and Ethan
- Absent / regrets: None
Agenda
1. Future presentations (Regarding diagrams for the model).
2. Tips for future presentations in general and specifics of the next presentation.
3. Initial basic model for a simple proof of concept and results.
Progress Since Last Meeting
- Made two versions of an initial model which generated the following results: ~14% (raw
pixels) and ~34% with backbone feature extraction for pretrained model resnet18
(pretrained).
- Data prepared and cleaned for use in the initial modeling.
- Creation of a github and rolling archive that now is in GitHub.
- Addressed a specific day to work on the website interface (Planning).
Discussion and Decisions
1. Future Presentations
- Discussion: Discussed the specifics for the next presentation, such as it being a more
technical presentation in the second week of October. Also, discussed some of the
approaches such as being aware of the diagrams and possible uses for it. Specifically,
State Machine and Use Case diagrams.
- Decision: Will look into the diagram that best fits the Machine Learning features. Also,
will include the User Case for the website which the users can get into contact with.
- Open Questions: None
2. Tips for future presentations in general and specifics of the next presentation
- Discussion: Discussed about the specifics of the diagrams. For instance, since this
project focuses on Machine Learning and models, we might need to consider different
approaches to the structure of the diagrams.
- Decision: After receiving feedback, have decided to make some sort of diagrams that are
effective and useful regarding the representation of the model.
- Open Questions: None
3. Initial basic model for a simple proof of concept and results
- Discussion: Discussed briefly about the initial model and some results generated.
- Decision: Decided to continue developing the model further on, and improving results.
- Open Questions: None
Action Items
# Action Item Owner Due Status
1 Schedule next
meeting
Vinny 24/09 Done
2 Schedule day to
work website
together
Vinny 24/09 Done
3 Initial version of
website
Vinny 27/09 In progress
4 Improvement in
model’s versions
Ethan 27/09 In progress
5 Setup the
environment for
the website on
Droplet
Vinny 27/09 Not Started
6 Manipulating
datasets
Ethan 01/10 In Progress
Risk and Blockers
- Nothing blocking progress.
Next Meeting
- 10/01 / 10:00am / In Person
- Focus: Second version of the model, initial website interface and future presentation
information for the specific state of the project.

Weekly Meeting Minutes - Vinny&Ethan
Project: Geoguesser
Meeting #03 | Week 03 | Date 2026-09-10

Time: 10:00am - 10:30am (30 minutes)
Location: In Person
Facilitator: Ethan
Note-taker: Vinny

Attendance
Present: Vinny and Ethan
Absent / regrets: None

Agenda
1. Complete Presentation
2. Highlight key features
3. Create epics & user stories
3. Think about potential add-ons

Progress Since Last Meeting
Found the datasets we plan to use.
Have determined the technical requirements, specific technologies, tools, programming languages and frameworks planned for the project.
Have created out high-level deliverables.
Defined the research question of the project
Outlined main scope of the project.
Completed Presentation.

Discussion and Decisions
1. Complete Presentation
Discussion: Discussed what needs to be on the presentation and whether or not we are expected to deviate from the presentation template.
Decision: Follow the presentation template, not expected to be 
Open questions: None.

2. Highlight key features
Discussion: Discussed what features that people already look for when guessing country.
Decision: Decided to potentially focus on this as future features for the project. 
Open questions: None.

3. Create epics & user stories
Discussion: Discussed what epics & user stories are; epics are the narrative goals of the project, while user stories are the user experience for the project.
Decision: Ethan will focus on the epics & user stories for the presentation.
Open questions: None.

4. Think about potential add-ons
Discussion: Discussed about potential add-ons to the project should things go well.
Decision: Decided to think about potentially making a model to predict city-level should modelling countries go better than anticipated.
Open questions: None.

Action Items	
#
Action Item
Owner
Due
Status
1
Schedule next meeting
Vinny
09/16
Done
2
Complete 1st Page of Presentation
Vinny 
09/13
In Progress
3
Complete 2nd Page of Presentation
Ethan
09/13
In Progress


4
Work on creating proof of concept model
Ethan
09/25
Not Started
5
Work on creating basic website
Vinny
09/25
Not Started
6
Clean up one of the datasets in potential use
Vinny
09/25
In Progress



Risk and Blockers
Nothing blocking progress.

Next Meeting
09/17 / 10:00am / In Person
Focus: Initial model & Proof of concept

Weekly Meeting Minutes - Vinny&Ethan
Project: Geoguesser
Meeting #02 | Week 02 | Date 2026-09-03

Time: 10:00am - 10:30am (30 minutes)
Location: In Person
Facilitator: Ethan
Note-taker: Vinny

Attendance
Present: Vinny and Ethan
Absent / regrets: None

Agenda
1. Datasets for project use.	2. Droplet limitations space concern.	   3. Interface structure	4. Initial model targeting

Progress Since Last Meeting
Narrowed down the topic for a single more elaborated choice. Furthermore, we have also found some useful datasets in order to see the feasibility of the project and the quality of the data to be used.
Narrowed down the main project idea - Done.
Searched for datasets to use in the project - Done.
Brainstorming two other possible topics - In Progress.

Discussion and Decisions
1. Datasets for project use.
Discussion: Discussed the findings of two datasets for project use.
Decision: Decided to use a part of the dataset, or even manually select a mixture of images for better use.
Open questions: None.

2. Droplet limitations space concern.
Discussion: Raised the concern about Droplet limitations, such as the size of the droplet since datasets with images are heavy.
Decision: Decided to take parts/mix of the images for dataset, selecting it for better model training and better handling of the Droplet space. Also, the possibility of increasing the space was addressed and it’s something that we can do.
Open questions: None.

3. Interface Structure
Discussion: Discussed interface structures such as the gamification and how the user will interact with/against the model.
Decision: Decided to stick with the idea of Geoguesser and the “gamification” of the user vs model interaction.
Open questions: Have not yet defined an exact interface structure, but looking towards something like uploading images for the user vs model “game”.

4. Initial Model Targeting
Discussion: Discussed if the model is going to be targeting bigger targets such as countries rather than a very specific target like streets.
Decision: Decided that the model will initially target countries rather than regions or streets, or any other small target.
Open questions: Later on, depending on the model’s performance, the idea of targeting smaller points could be reasonable.

Action Items	
#
Action Item
Owner
Due
Status
1
Schedule next meeting
Vinny
09/09
Done
2
Coming up with a research question
Vinny
13/09
In Progress
3
Outline the Scope of the project (tasks, functionalities, features)
Ethan
13/09
Not Started


4
High Level Deliverables: Lists tangible deliverables for the project
Ethan
13/09
Not Started
5
Define technical requirements, specific technologies, tools, programming languages and frameworks
Vinny
13/09
Not Started
6
Finding datasets
Ethan
09/09
Done



Risk and Blockers
Nothing blocking progress.

Next Meeting
10/09 / 10:00am / In Person
Focus: Presentation specifics, examples of “Epics” from the presentation template, guidance on writing the high level deliverables, questions about “rolling archive” and “cadence”. Also, ask some guidance regarding the coming up of a research question for our specific project.

Meetings Notes: Sept 10, 2026:
Not all epics have to be one-to-one for user stories. Since, our is more a “research approach” than a Software App.

Use the template as it is. Can add slides after it.

Rolling archive as md file (in GitHub). See history as a whole. Concrete snapshots of everything (meetings, progress, AI logs, github info…) “Where are we at?”

Research question: Given a random location in the world, how quickly or something else the model can do/achieve.

Highlight key features people use/do for guessing the country (road construction, architecture, signs (language), nature (biomes)…) → Future features.

Idea: Guess attempts (maybe hints).
