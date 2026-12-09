-- Reset Path 2.0 — Supabase Row-Level Security (RLS) & Least-Privilege Policies
-- Covers all 33 PostgreSQL public tables (19 normalized v2 schema + 14 FastAPI SQLAlchemy ORM tables).

-- ============================================================================
-- 1. Enable RLS on all 19 normalized v2 tables
-- ============================================================================
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE career_goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE repositories ENABLE ROW LEVEL SECURITY;
ALTER TABLE repository_files ENABLE ROW LEVEL SECURITY;
ALTER TABLE code_embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE skill_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE job_descriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE analysis_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE resumes ENABLE ROW LEVEL SECURITY;
ALTER TABLE interview_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE interview_answers ENABLE ROW LEVEL SECURITY;
ALTER TABLE learning_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE learning_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE progress_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE model_usage ENABLE ROW LEVEL SECURITY;

-- ============================================================================
-- 2. Strict per-user RLS policies (auth.uid() isolation)
-- ============================================================================
DROP POLICY IF EXISTS profiles_own ON profiles;
CREATE POLICY profiles_own ON profiles
    FOR ALL
    USING (auth.uid() = auth_user_id)
    WITH CHECK (auth.uid() = auth_user_id);

DROP POLICY IF EXISTS career_goals_own ON career_goals;
CREATE POLICY career_goals_own ON career_goals
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS repositories_own ON repositories;
CREATE POLICY repositories_own ON repositories
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS repository_files_own ON repository_files;
CREATE POLICY repository_files_own ON repository_files
    FOR ALL
    USING (
        repository_id IN (
            SELECT r.id FROM repositories r
            JOIN profiles p ON p.id = r.user_id
            WHERE p.auth_user_id = auth.uid()
        )
    )
    WITH CHECK (
        repository_id IN (
            SELECT r.id FROM repositories r
            JOIN profiles p ON p.id = r.user_id
            WHERE p.auth_user_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS code_embeddings_own ON code_embeddings;
CREATE POLICY code_embeddings_own ON code_embeddings
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS skills_read_only ON skills;
CREATE POLICY skills_read_only ON skills
    FOR SELECT USING (TRUE);

DROP POLICY IF EXISTS skill_evidence_own ON skill_evidence;
CREATE POLICY skill_evidence_own ON skill_evidence
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS job_descriptions_own ON job_descriptions;
CREATE POLICY job_descriptions_own ON job_descriptions
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS agent_runs_own ON agent_runs;
CREATE POLICY agent_runs_own ON agent_runs
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS analysis_reports_own_or_shared ON analysis_reports;
CREATE POLICY analysis_reports_own_or_shared ON analysis_reports
    FOR SELECT USING (
        is_public = TRUE
        OR user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid())
    );

DROP POLICY IF EXISTS analysis_reports_write_own ON analysis_reports;
CREATE POLICY analysis_reports_write_own ON analysis_reports
    FOR INSERT WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS analysis_reports_update_own ON analysis_reports;
CREATE POLICY analysis_reports_update_own ON analysis_reports
    FOR UPDATE
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS analysis_reports_delete_own ON analysis_reports;
CREATE POLICY analysis_reports_delete_own ON analysis_reports
    FOR DELETE USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS resumes_own ON resumes;
CREATE POLICY resumes_own ON resumes
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS interview_sessions_own ON interview_sessions;
CREATE POLICY interview_sessions_own ON interview_sessions
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS interview_answers_own ON interview_answers;
CREATE POLICY interview_answers_own ON interview_answers
    FOR ALL
    USING (
        session_id IN (
            SELECT s.id FROM interview_sessions s
            JOIN profiles p ON p.id = s.user_id
            WHERE p.auth_user_id = auth.uid()
        )
    )
    WITH CHECK (
        session_id IN (
            SELECT s.id FROM interview_sessions s
            JOIN profiles p ON p.id = s.user_id
            WHERE p.auth_user_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS learning_plans_own ON learning_plans;
CREATE POLICY learning_plans_own ON learning_plans
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS learning_tasks_own ON learning_tasks;
CREATE POLICY learning_tasks_own ON learning_tasks
    FOR ALL
    USING (
        plan_id IN (
            SELECT lp.id FROM learning_plans lp
            JOIN profiles p ON p.id = lp.user_id
            WHERE p.auth_user_id = auth.uid()
        )
    )
    WITH CHECK (
        plan_id IN (
            SELECT lp.id FROM learning_plans lp
            JOIN profiles p ON p.id = lp.user_id
            WHERE p.auth_user_id = auth.uid()
        )
    );

DROP POLICY IF EXISTS progress_snapshots_own ON progress_snapshots;
CREATE POLICY progress_snapshots_own ON progress_snapshots
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS ai_conversations_own ON ai_conversations;
CREATE POLICY ai_conversations_own ON ai_conversations
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS user_preferences_own ON user_preferences;
CREATE POLICY user_preferences_own ON user_preferences
    FOR ALL
    USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()))
    WITH CHECK (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS model_usage_own ON model_usage;
CREATE POLICY model_usage_own ON model_usage
    FOR SELECT USING (user_id IN (SELECT id FROM profiles WHERE auth_user_id = auth.uid()));

-- Least privilege on catalog and user tables for untrusted PostgREST roles
REVOKE TRUNCATE, TRIGGER, REFERENCES ON
    profiles, career_goals, repositories, repository_files, code_embeddings,
    skills, skill_evidence, job_descriptions, agent_runs, analysis_reports,
    resumes, interview_sessions, interview_answers, learning_plans, learning_tasks,
    progress_snapshots, ai_conversations, user_preferences, model_usage
    FROM anon, authenticated;

REVOKE INSERT, UPDATE, DELETE ON
    profiles, career_goals, repositories, repository_files, code_embeddings,
    skills, skill_evidence, job_descriptions, agent_runs, analysis_reports,
    resumes, interview_sessions, interview_answers, learning_plans, learning_tasks,
    progress_snapshots, ai_conversations, user_preferences, model_usage
    FROM anon;

REVOKE INSERT, UPDATE, DELETE ON skills, model_usage FROM authenticated;

-- ============================================================================
-- 3. Lock down all 14 FastAPI / SQLAlchemy ORM tables from direct PostgREST access
--    Backend services connect via server-side PostgreSQL role and enforce auth/ownership in FastAPI.
-- ============================================================================
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE research_projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE research_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE claims ENABLE ROW LEVEL SECURITY;
ALTER TABLE evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE conflicts ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE career_analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_runs_v2 ENABLE ROW LEVEL SECURITY;
ALTER TABLE analysis_reports_v2 ENABLE ROW LEVEL SECURITY;
ALTER TABLE interview_sessions_v2 ENABLE ROW LEVEL SECURITY;
ALTER TABLE code_chunks_v2 ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_conversations_v2 ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE
    users, research_projects, research_tasks, sources, claims, evidence,
    conflicts, reports, career_analyses, agent_runs_v2, analysis_reports_v2,
    interview_sessions_v2, code_chunks_v2, ai_conversations_v2
    FROM anon, authenticated, PUBLIC;
