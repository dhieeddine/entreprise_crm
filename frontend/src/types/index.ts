export type UserRole = 'ADMIN' | 'COMMERCIAL';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Commercial {
  id: number;
  full_name: string;
  email: string;
}

export type CustomerStatus = 'ACTIF' | 'PROSPECT' | 'INACTIF';

export interface Customer {
  id: number;
  first_name: string;
  last_name: string;
  company: string;
  email: string;
  phone: string;
  address: string;
  city: string;
  country: string;
  status: CustomerStatus;
  assigned_to: number | null;
  created_at: string;
  updated_at: string;
}

export type OpportunityStatus = 'NOUVEAU' | 'EN_COURS' | 'EN_NEGOCIATION' | 'GAGNE' | 'PERDU';

export interface Opportunity {
  id: number;
  title: string;
  description: string;
  customer_id: number;
  assigned_to: number | null;
  amount: number;
  status: OpportunityStatus;
  expected_close_date: string | null;
  created_at: string;
  updated_at: string;
}

export interface CustomerDetail extends Customer {
  opportunities: Opportunity[];
  sales_service_available: boolean;
  sales_service_error: string | null;
}

export interface CustomerStats {
  total_customers: number;
  by_status: Record<string, number>;
}

export interface SalesStats {
  total_opportunities: number;
  won_opportunities: number;
  lost_opportunities: number;
  estimated_revenue: number;
  won_revenue: number;
  by_status: Record<string, number>;
}

export interface NotificationItem {
  id: number;
  event_id: string;
  event_type: string;
  title: string;
  message: string;
  recipient_user_id: number | null;
  resource_type: string;
  resource_id: number | null;
  is_read: boolean;
  correlation_id: string;
  created_at: string;
}
