# Sample Test Cases & Verification Matrix

Automated implementations live in:
- `tests/test_forward_chaining.py`
- `tests/test_backward_chaining.py`

Run via:
```bash
pytest -v
# or
python -m unittest discover -s tests -v
```

| ID | Algorithm | Scenario | Input Facts / Conditions | Expected Output |
|----|-----------|----------|--------------------------|-----------------|
| FC-01 | Forward Chaining | Strong Python + Statistics AI student | `Python(Advanced)`, `C++(Intermediate)`, `Statistics`, `Mathematics`, `DSA`, interests: `AI`, `ML` | Derives `Quantitative_Python` (`R01`), `Artificial_Intelligence_and_ML` (`R11`/`R09`), `Data_Science` (`R12`), `AI_Engineer` (`R26`), `Researcher` (`R33`), `Python` (`R34`) |
| FC-02 | Forward Chaining | Web Development student | `JavaScript(Advanced)`, `Web Development` tech, interests: `Web Dev`, `UI/UX` | Derives `Web_Development`, `Human_Computer_Interaction`, `Web_Developer`, `UI_UX_Designer` |
| FC-03 | Forward Chaining | Cybersecurity student | `C(Intermediate)`, `Computer Networks`, `Operating Systems`, interest: `Cybersecurity` | Derives `Network_Systems`, `Low_Level_Systems`, `Cybersecurity`, `Cybersecurity_Analyst` |
| FC-04 | Forward + Skill Gap | Incomplete prerequisites | `Python(Intermediate)`, interest: `AI`, missing `Statistics` & `Mathematics` | Does **not** fire `AI & ML`; Skill Gap reports `Statistics` and `Mathematics` missing |
| FC-05 | Forward Chaining | Multiple interests & deduplication | `Python`, `Java`, `JavaScript`, `SQL`, `Statistics`, `Math`, `OOP`, `DBMS`, 4 interests | Derives 4+ unique specializations with zero duplicate conclusions |
| FC-06 | Forward Chaining | Insufficient information | All languages `Not Familiar`, no tech knowledge, no interests | `0` rules fired, `0` derived facts |
| FC-07 | Forward + SQLite | Dynamic KB update | Add rule `R99` (`Rust -> Systems_Programming`) into SQLite | Subsequent inference immediately derives `Systems_Programming` |
| BC-01 | Backward Chaining | Multi-hop specialization goal | Goal: `Recommend_Specialization(Student1, Artificial_Intelligence_and_ML)` | Returns `TRUE`, satisfies `R01` then `R09` |
| BC-02 | Backward Chaining | Three-hop career goal | Goal: `Recommend_Career(Student1, AI_Engineer)` | Returns `TRUE`, satisfies `R01` → `R09` → `R26` |
| BC-03 | Backward Chaining | Missing prerequisite | Python + AI interest (no Statistics) | Returns `FALSE`, flags `Statistics` in `missing_facts` |
| BC-04 | Backward Chaining | Direct base fact | Fact `Student_Knows(Student1, Python)` already present | Returns `TRUE` with `status="FACT"`, `0` rules fired |
| BC-05 | Backward Chaining | Cycle detection | `A → B` and `B → A` rules | Terminates cleanly, returns `FALSE`, logs `CYCLE` |
| BC-06 | Backward + SQLite | Dynamic rule toggle | Disable `R09`, `R10`, `R11` in SQLite | Same goal switches from `TRUE` to `FALSE` |
