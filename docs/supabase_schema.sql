-- Run in Supabase: Dashboard > SQL Editor > New query.
create table if not exists memorization (
  ayah        integer primary key,
  surah       integer not null,
  status      text    not null,
  ease        real    not null default 2.5,
  interval    real    not null default 0,
  reviews     integer not null default 0,
  next_review text,
  updated     text    not null
);
create table if not exists bookmarks (
  ayah    integer primary key,
  note    text not null default '',
  created text not null
);
create table if not exists quiz_results (
  id        bigint generated always as identity primary key,
  taken     text    not null,
  quiz_type text    not null,
  correct   integer not null,
  total     integer not null
);
create table if not exists activity (
  id     bigint generated always as identity primary key,
  day    text not null,
  kind   text not null,
  detail text not null default ''
);
-- Keep RLS on so the public anon key can't read/write these tables.
-- The app connects server-side with the service_role key (kept in Streamlit secrets).
alter table memorization enable row level security;
alter table bookmarks    enable row level security;
alter table quiz_results enable row level security;
alter table activity     enable row level security;
