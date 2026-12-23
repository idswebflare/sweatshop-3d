
create or replace function ss_st(s jsonb) returns jsonb language sql immutable set search_path=public as $$
  select jsonb_build_object(
    'fls', coalesce((select jsonb_agg(i-1) from jsonb_array_elements(coalesce(s->'fl','[]'::jsonb)) with ordinality e(v,i) where (v->>'u') = '1' and i<=10), '[0]'::jsonb),
    'w', coalesce((select jsonb_agg(jsonb_build_array(
        (select count(*) from jsonb_array_elements(coalesce(v->'d','[]')) d where d->>'w'='analyst'),
        (select count(*) from jsonb_array_elements(coalesce(v->'d','[]')) d where d->>'w'='pioneer'),
        (select count(*) from jsonb_array_elements(coalesce(v->'d','[]')) d where d->>'w'='leader')) order by i)
      from jsonb_array_elements(coalesce(s->'fl','[]'::jsonb)) with ordinality e(v,i) where i<=10), '[]'::jsonb),
    'sal', least(5,greatest(0,coalesce(case when jsonb_typeof(s->'sal')='number' then (s->>'sal')::numeric::int end,0))),
    'bat', least(5,greatest(0,coalesce(case when jsonb_typeof(s->'bat')='number' then (s->>'bat')::numeric::int end,0))),
    'phu', coalesce((s->'ph'->>'u')='1',false),
    'pb', coalesce((select sum(((o::int & 1)>0)::int*2 + ((o::int & 2)>0)::int*5 + ((o::int & 4)>0)::int*10 + ((o::int & 8)>0)::int*20) from jsonb_each_text(coalesce(s->'ph'->'o','{}'::jsonb)) x(k,o) where o ~ '^\d+$'),0)/100.0,
    'coins', case when jsonb_typeof(s->'coins')='number' then greatest(0,(s->>'coins')::float8) else 0 end)
$$;

-- ceiling on coins per second from the workers actually employed, with every boost maxed, nonstop bonks and gifts
create or replace function ss_rate(st jsonb) returns float8 language plpgsql immutable set search_path=public as $$
declare fm float8[] := '{1,3.5,12,45,160,600,2200,8000,30000,120000}'; salm float8[] := '{1,1.6,2.5,4,7,12}';
  bb float8[] := '{4,18,80,400,2500,16000}'; bp float8[] := '{.01,.015,.02,.03,.04,.05}';
  sal int := (st->>'sal')::int; bat int := (st->>'bat')::int; pb float8 := (st->>'pb')::float8;
  inc float8 := 0; top int := 0; topinc float8 := 0; i int; one float8; a float8; p float8; l float8; lead float8;
begin
  for i in select (jsonb_array_elements_text(st->'fls'))::int loop
    a := least(12,coalesce((st->'w'->i->>0)::float8,0)); p := least(3,coalesce((st->'w'->i->>1)::float8,0)); l := least(1,coalesce((st->'w'->i->>2)::float8,0));
    lead := case when l>0 then 1.2 else 1 end;
    one := (a*3*lead + p*35*lead + l*120)*fm[i+1]*salm[sal+1]*0.35*1.1*1.45*2;
    inc := inc + one; if i >= top then top := i; topinc := one; end if;
  end loop;
  return 2.2*inc*(1+pb) + 9*(bb[bat+1]*power(fm[top+1],0.75) + topinc*(1+pb)*bp[bat+1]*(1+0.15*top));
end $$;

-- most wealth a fresh game could reach after secs of play (from a maxed-out simulation)
create or replace function ss_env(secs float8) returns float8 language plpgsql immutable set search_path=public as $$
declare t float8[] := '{10,14,19,25,32,41,52,66,84,106,134,169,212,266,334,419,525,657,822,1029,1287,1610,2014,2519,3150,3939,4925,6157,7697,9622,12029,15037,18797,23497,29372,36716,45896,57371,71715,89645,112057,140072,175091,218865,273582,341979,427475,534345,667932,834916,1043646,1304559}'; w float8[] := '{5.8670e+2,7.6138e+2,9.7974e+2,1.2418e+3,1.5475e+3,1.9405e+3,2.4209e+3,3.0322e+3,5.1142e+3,7.9307e+3,1.5728e+4,3.3035e+4,6.1932e+4,1.3674e+5,3.5767e+5,1.3396e+6,6.0543e+6,1.3277e+7,7.6194e+7,3.5079e+8,1.3186e+9,2.7612e+10,1.4129e+11,5.8838e+11,1.5562e+12,2.7139e+12,4.2283e+12,6.0400e+12,8.4098e+12,1.1245e+13,1.4773e+13,1.9389e+13,2.4911e+13,3.2134e+13,4.0774e+13,5.2076e+13,6.5597e+13,8.2426e+13,1.0444e+14,1.3078e+14,1.6522e+14,2.0643e+14,2.6033e+14,3.2482e+14,4.0508e+14,5.1007e+14,6.3567e+14,7.9996e+14,9.9650e+14,1.2536e+15,1.5611e+15,1.9439e+15}'; i int; f float8;
begin
  if secs <= t[1] then return w[1]; end if;
  for i in 2..array_length(t,1) loop
    if secs <= t[i] then f := ln(secs/t[i-1])/ln(t[i]/t[i-1]); return exp(ln(w[i-1]) + f*(ln(w[i])-ln(w[i-1]))); end if;
  end loop;
  return w[array_length(w,1)];
end $$;

create or replace function ss_check(p_prev jsonb, p_at timestamptz, p_new jsonb) returns text language plpgsql set search_path=public as $$
declare a jsonb; b jsonb := ss_st(p_new); secs float8; gain float8; allow float8 := 0;
  f10 float8 := case when jsonb_typeof(p_new->'f10')='number' then (p_new->>'f10')::float8 end;
  pt float8 := case when jsonb_typeof(p_new->'pt')='number' then greatest(0,(p_new->>'pt')::float8) else 0 end;
  fresh jsonb := '{"fls":[0],"w":[[1,0,0]],"sal":0,"bat":0,"pb":0,"phu":false,"coins":150}';
begin
  if f10 is not null and (f10 < 1800 or f10 > pt + 120) then return 'f10'; end if;
  if p_prev is null then
    if (b->>'coins')::float8 + ss_cost(fresh, b) > 2*ss_env(least(pt, 400*3600)) + 5000 then return 'start'; end if;
    return null;
  end if;
  a := ss_st(p_prev);
  secs := least(greatest(extract(epoch from now() - p_at), 0), 6*3600) + 20;
  gain := ss_rate(a)*secs*1.5 + 2000;
  select coalesce(sum(greatest(0,coalesce((od->>'pp')::float8,0))),0) into allow
    from jsonb_array_elements(coalesce(p_prev->'fl','[]')) with ordinality f(ov,fi)
    cross join lateral jsonb_array_elements(coalesce(ov->'d','[]')) with ordinality d(od,di)
    where od->>'o'='1' and coalesce(p_new->'fl'->(fi::int-1)->'d'->(di::int-1)->>'o','0') <> '1' and jsonb_typeof(od->'pp')='number';
  if (b->>'coins')::float8 + ss_cost(a, b) > (a->>'coins')::float8 + gain + allow then return 'jump'; end if;
  return null;
end $$;
drop function if exists ss_sim(float8);
revoke all on function ss_st(jsonb), ss_rate(jsonb), ss_env(float8), ss_check(jsonb,timestamptz,jsonb) from public, anon, authenticated;
