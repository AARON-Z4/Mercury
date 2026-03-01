-- db/rls_policies.sql

-- Enable Row Level Security (RLS)
ALTER TABLE public.zones ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.zone_events ENABLE ROW LEVEL SECURITY;

-- Note: The logic assumes `auth.uid()` corresponds to the `tenant_id`
-- If `tenant_id` is a claim on the JWT instead, you'd extract it using:
-- ((current_setting('request.jwt.claims', true))::jsonb ->> 'tenant_id')::uuid

-- Zones Isolation
CREATE POLICY "Tenant isolation for zones insert" 
ON public.zones FOR INSERT 
WITH CHECK (tenant_id = auth.uid());

CREATE POLICY "Tenant isolation for zones select" 
ON public.zones FOR SELECT 
USING (tenant_id = auth.uid());

CREATE POLICY "Tenant isolation for zones update" 
ON public.zones FOR UPDATE 
USING (tenant_id = auth.uid());

CREATE POLICY "Tenant isolation for zones delete" 
ON public.zones FOR DELETE 
USING (tenant_id = auth.uid());

-- Sessions Isolation
CREATE POLICY "Tenant isolation for sessions insert" 
ON public.sessions FOR INSERT 
WITH CHECK (tenant_id = auth.uid());

CREATE POLICY "Tenant isolation for sessions select" 
ON public.sessions FOR SELECT 
USING (tenant_id = auth.uid());

CREATE POLICY "Tenant isolation for sessions update" 
ON public.sessions FOR UPDATE 
USING (tenant_id = auth.uid());

CREATE POLICY "Tenant isolation for sessions delete" 
ON public.sessions FOR DELETE 
USING (tenant_id = auth.uid());

-- Zone Events Isolation
CREATE POLICY "Tenant isolation for zone_events insert" 
ON public.zone_events FOR INSERT 
WITH CHECK (tenant_id = auth.uid());

CREATE POLICY "Tenant isolation for zone_events select" 
ON public.zone_events FOR SELECT 
USING (tenant_id = auth.uid());

CREATE POLICY "Tenant isolation for zone_events update" 
ON public.zone_events FOR UPDATE 
USING (tenant_id = auth.uid());

CREATE POLICY "Tenant isolation for zone_events delete" 
ON public.zone_events FOR DELETE 
USING (tenant_id = auth.uid());
