-- Smart Student Academic Advisor - SQLite Relational Schema
-- Foreign keys are enforced via PRAGMA foreign_keys = ON in db_manager.py

CREATE TABLE IF NOT EXISTS Students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_code TEXT UNIQUE NOT NULL,
    name TEXT DEFAULT 'Anonymous Student',
    department TEXT NOT NULL,
    academic_year TEXT NOT NULL,
    cgpa REAL,
    completed_courses TEXT DEFAULT '[]',
    technical_knowledge TEXT DEFAULT '[]',
    career_preferences TEXT DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS Student_Skills (
    skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    skill_name TEXT NOT NULL,
    proficiency_level TEXT NOT NULL CHECK (
        proficiency_level IN ('Not Familiar', 'Beginner', 'Intermediate', 'Advanced')
    ),
    UNIQUE(student_id, skill_name),
    FOREIGN KEY (student_id) REFERENCES Students(student_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Student_Interests (
    interest_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    interest_name TEXT NOT NULL,
    UNIQUE(student_id, interest_name),
    FOREIGN KEY (student_id) REFERENCES Students(student_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Knowledge_Facts (
    fact_id INTEGER PRIMARY KEY AUTOINCREMENT,
    predicate TEXT NOT NULL,
    subject TEXT NOT NULL,
    object TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'General',
    subject_type TEXT DEFAULT 'Concept',
    object_type TEXT DEFAULT 'Concept',
    description TEXT DEFAULT '',
    is_editable INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(predicate, subject, object)
);

CREATE TABLE IF NOT EXISTS Production_Rules (
    rule_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    conclusion_predicate TEXT NOT NULL,
    conclusion_subject TEXT NOT NULL,
    conclusion_object TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 50,
    category TEXT NOT NULL DEFAULT 'Specialization',
    explanation_template TEXT DEFAULT '',
    enabled INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS Rule_Conditions (
    condition_id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id TEXT NOT NULL,
    predicate TEXT NOT NULL,
    subject TEXT NOT NULL,
    object TEXT NOT NULL,
    negated INTEGER NOT NULL DEFAULT 0,
    label TEXT DEFAULT '',
    FOREIGN KEY (rule_id) REFERENCES Production_Rules(rule_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Recommendations (
    recommendation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    student_label TEXT NOT NULL,
    recommendation_type TEXT NOT NULL,
    recommended_item TEXT NOT NULL,
    compatibility_score REAL NOT NULL,
    matched_conditions TEXT DEFAULT '[]',
    missing_conditions TEXT DEFAULT '[]',
    triggered_rules TEXT DEFAULT '[]',
    explanation TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES Students(student_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Reasoning_History (
    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    student_label TEXT NOT NULL,
    algorithm TEXT NOT NULL CHECK (algorithm IN ('Forward Chaining', 'Backward Chaining', 'Simulator')),
    goal TEXT DEFAULT '',
    result TEXT NOT NULL,
    rules_fired_count INTEGER NOT NULL DEFAULT 0,
    derived_facts_count INTEGER NOT NULL DEFAULT 0,
    trace_json TEXT DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES Students(student_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Academic_Catalog (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_type TEXT NOT NULL CHECK (item_type IN ('Specialization', 'Career', 'Subject', 'Language')),
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    summary TEXT DEFAULT '',
    required_languages TEXT DEFAULT '[]',
    required_skills TEXT DEFAULT '[]',
    recommended_subjects TEXT DEFAULT '[]',
    prerequisites TEXT DEFAULT '[]',
    relevant_interests TEXT DEFAULT '[]',
    learning_path TEXT DEFAULT '[]',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS FOL_Statements (
    fol_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    formula TEXT NOT NULL UNIQUE,
    english TEXT NOT NULL,
    explanation TEXT DEFAULT '',
    category TEXT DEFAULT 'General'
);

-- Indexes for fast lookup during inference and graph construction
CREATE INDEX IF NOT EXISTS idx_facts_predicate ON Knowledge_Facts(predicate);
CREATE INDEX IF NOT EXISTS idx_facts_category ON Knowledge_Facts(category);
CREATE INDEX IF NOT EXISTS idx_rule_conditions_rule ON Rule_Conditions(rule_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_student ON Recommendations(student_id);
CREATE INDEX IF NOT EXISTS idx_history_algorithm ON Reasoning_History(algorithm);
