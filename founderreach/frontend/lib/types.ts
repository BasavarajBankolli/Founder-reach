export type Profile = {
  name: string; education: string[]; skills: string[]; languages: string[]; experience: string[];
  projects: string[]; interests: string[]; industries: string[]; locations: string[];
  desired_roles: string[]; career_goals: string;
};
export type Founder = { id: number; name: string; designation: string; linkedin_url: string; background: string;
  public_email: string; email_status: string; source_url: string };
export type Startup = { id: number; name: string; website: string; description: string; industry: string;
  location: string; stage: string; funding_info: string; tech_stack: string[]; source_url: string;
  last_verified_at: string | null; founders: Founder[] };
export type Factor = { name: string; weight: number; score: number; evidence: string; unknown: boolean };
export type Match = { founder_id: number; founder_name: string; designation: string; startup_id: number;
  startup_name: string; industry: string; location: string; score: number; factors: Factor[];
  unknown: string[]; explanation: string; email_status: string };
