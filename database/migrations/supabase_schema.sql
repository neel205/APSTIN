-- ====================================================================
-- APSTIN — Supabase PostgreSQL Database Schema & RLS Security Policies
-- ====================================================================

-- Enable pgcrypto extension for gen_random_uuid() if required
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- --------------------------------------------------------------------
-- 1. USER PROFILES TABLE
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT,
    avatar_url TEXT NULL,
    provider TEXT DEFAULT 'email',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable Row Level Security (RLS) on profiles
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

-- Profiles RLS Security Policies
DROP POLICY IF EXISTS "Users can view their own profile" ON public.profiles;
CREATE POLICY "Users can view their own profile"
    ON public.profiles FOR SELECT
    USING (auth.uid() = id);

DROP POLICY IF EXISTS "Users can insert their own profile" ON public.profiles;
CREATE POLICY "Users can insert their own profile"
    ON public.profiles FOR INSERT
    WITH CHECK (auth.uid() = id);

DROP POLICY IF EXISTS "Users can update their own profile" ON public.profiles;
CREATE POLICY "Users can update their own profile"
    ON public.profiles FOR UPDATE
    USING (auth.uid() = id);

DROP POLICY IF EXISTS "Users can delete their own profile" ON public.profiles;
CREATE POLICY "Users can delete their own profile"
    ON public.profiles FOR DELETE
    USING (auth.uid() = id);


-- --------------------------------------------------------------------
-- 2. SOLUTION HISTORY TABLE
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.solution_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    problem TEXT NOT NULL,
    category TEXT,
    answer TEXT,
    steps JSONB,
    ai_explanation JSONB,
    graph_image TEXT NULL,
    execution_time_ms INTEGER NULL,
    is_favorite BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Ensure existing legacy records with NULL are safely normalized to FALSE
UPDATE public.solution_history SET is_favorite = FALSE WHERE is_favorite IS NULL;

-- Indexes for ultra-fast user history queries and sorting
CREATE INDEX IF NOT EXISTS idx_solution_history_user_id ON public.solution_history(user_id);
CREATE INDEX IF NOT EXISTS idx_solution_history_created_at ON public.solution_history(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_solution_history_user_created ON public.solution_history(user_id, created_at DESC);

-- Enable Row Level Security (RLS) on solution_history
ALTER TABLE public.solution_history ENABLE ROW LEVEL SECURITY;

-- Solution History RLS Security Policies (User Isolation)
DROP POLICY IF EXISTS "Users can select their own history" ON public.solution_history;
CREATE POLICY "Users can select their own history"
    ON public.solution_history FOR SELECT
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can insert their own history" ON public.solution_history;
CREATE POLICY "Users can insert their own history"
    ON public.solution_history FOR INSERT
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can update their own history" ON public.solution_history;
CREATE POLICY "Users can update their own history"
    ON public.solution_history FOR UPDATE
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can delete their own history" ON public.solution_history;
CREATE POLICY "Users can delete their own history"
    ON public.solution_history FOR DELETE
    USING (auth.uid() = user_id);


-- --------------------------------------------------------------------
-- 3. AUTOMATIC USER PROFILE CREATION TRIGGER ON SUPABASE SIGNUP
-- --------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, full_name, email, avatar_url, provider)
    VALUES (
        NEW.id,
        COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'name', 'APSTIN User'),
        NEW.email,
        COALESCE(NEW.raw_user_meta_data->>'avatar_url', NEW.raw_user_meta_data->>'picture', NULL),
        COALESCE(NEW.raw_app_meta_data->>'provider', 'email')
    )
    ON CONFLICT (id) DO UPDATE SET
        full_name = EXCLUDED.full_name,
        email = EXCLUDED.email,
        avatar_url = EXCLUDED.avatar_url,
        provider = EXCLUDED.provider,
        updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Trigger definition on auth.users
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();


-- --------------------------------------------------------------------
-- 4. CONTACT MESSAGES TABLE & RLS SECURITY POLICIES
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.contact_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    message TEXT NOT NULL,
    user_id UUID NULL REFERENCES auth.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_contact_messages_user_id ON public.contact_messages(user_id);
CREATE INDEX IF NOT EXISTS idx_contact_messages_created_at ON public.contact_messages(created_at DESC);

-- Enable Row Level Security (RLS)
ALTER TABLE public.contact_messages ENABLE ROW LEVEL SECURITY;

-- Contact Messages RLS Security Policies
DROP POLICY IF EXISTS "Allow public insert of contact messages" ON public.contact_messages;
CREATE POLICY "Allow public insert of contact messages"
    ON public.contact_messages FOR INSERT
    TO anon, authenticated
    WITH CHECK (true);

DROP POLICY IF EXISTS "Users can view their own contact messages" ON public.contact_messages;
CREATE POLICY "Users can view their own contact messages"
    ON public.contact_messages FOR SELECT
    USING (auth.uid() = user_id);
