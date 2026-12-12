-- SAMJHLY schema v1
create extension if not exists vector;

-- ---------- documents ----------
create table if not exists documents (
  id uuid primary key default gen_random_uuid(),
  owner_session_id text not null,
  title text not null,
  file_name text,
  file_type text not null check (file_type in ('pdf', 'text', 'url')),
  source_url text,
  storage_path text,
  status text not null default 'uploading'
    check (status in ('uploading', 'processing', 'ready', 'failed')),
  error_message text,
  page_count integer,
  chunk_count integer not null default 0,
  created_at timestamptz not null default now()
);

create index if not exists idx_documents_owner
  on documents (owner_session_id, created_at desc);

-- ---------- document_chunks ----------
create table if not exists document_chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  chunk_index integer not null,
  page_number integer,
  chunk_text text not null,
  embedding vector(1024),
  metadata jsonb not null default '{}'::jsonb,
  unique (document_id, chunk_index)
);

create index if not exists idx_chunks_document on document_chunks (document_id);
create index if not exists idx_chunks_embedding
  on document_chunks using hnsw (embedding vector_cosine_ops);

-- ---------- topics ----------
create table if not exists topics (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  topic_name text not null,
  description text,
  source_chunk_ids uuid[] not null default '{}'
);

create index if not exists idx_topics_document on topics (document_id);

-- ---------- questions ----------
create table if not exists questions (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  topic_id uuid references topics(id) on delete set null,
  question_text text not null,
  question_type text not null,
  difficulty text not null check (difficulty in ('easy', 'medium', 'hard')),
  language text not null default 'en',
  expected_concepts jsonb not null default '[]'::jsonb,
  source_chunk_ids uuid[] not null default '{}',
  created_at timestamptz not null default now()
);

create index if not exists idx_questions_document on questions (document_id);

-- ---------- attempts ----------
create table if not exists attempts (
  id uuid primary key default gen_random_uuid(),
  question_id uuid not null references questions(id) on delete cascade,
  student_answer text not null,
  score integer check (score between 0 and 100),
  verdict text,
  coverage text,
  language text not null default 'en',
  feedback text,
  correct_points jsonb not null default '[]'::jsonb,
  missing_points jsonb not null default '[]'::jsonb,
  misconceptions jsonb not null default '[]'::jsonb,
  citations jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_attempts_question on attempts (question_id, created_at desc);

-- ---------- topic_progress ----------
create table if not exists topic_progress (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  topic_id uuid not null references topics(id) on delete cascade,
  attempts_count integer not null default 0,
  average_score numeric,
  recent_score numeric,
  status text not null default 'not_started'
    check (status in ('not_started', 'provisional', 'weak', 'improving', 'strong')),
  updated_at timestamptz not null default now(),
  unique (document_id, topic_id)
);

-- ---------- security: block the public REST API, backend uses direct Postgres ----------
alter table documents enable row level security;
alter table document_chunks enable row level security;
alter table topics enable row level security;
alter table questions enable row level security;
alter table attempts enable row level security;
alter table topic_progress enable row level security;