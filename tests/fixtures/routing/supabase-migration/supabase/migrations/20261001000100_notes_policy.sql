create policy "notes owner select" on public.notes
  for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "notes owner insert" on public.notes
  for insert to authenticated
  with check ((select auth.uid()) = user_id);
