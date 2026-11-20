-- Associate application documents with a programme when checks depend on its deadline.
alter table documents
  add column program_id uuid references programs(id) on delete set null;

create index documents_user_program_idx on documents (user_id, program_id, created_at desc);
