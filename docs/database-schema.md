# KDC – Relational Database Schema Blueprint (PostgreSQL)

## 1. Design Principles
- **Numeric Precision:** Use `NUMERIC(12, 2)` for currency (INR) and `NUMERIC(12, 3)` for material quantities (e.g., `12.500` tonnes) — never use `FLOAT` for money or stock.
- **Separate Quantity Columns:** `requested_qty`, `approved_qty`, `ordered_qty`, `dispatched_qty`, `received_qty`, `consumed_qty`, and `available_qty` are stored in their respective lifecycle tables and never overwritten.
- **Auditability:** All core tables include `created_at`, `updated_at`, and `created_by` foreign keys.

---

## 2. Core Entity Groups

### Group A: Identity, Roles & Site Access
1. **`roles`**: `id`, `name` (`super_admin`, `management`, `procurement_manager`, `project_manager`, `site_supervisor`, `inventory_manager`, `accounts`), `description`
2. **`users`**: `id`, `employee_code` (unique), `full_name`, `email` (unique), `phone`, `hashed_password`, `role_id` (FK -> `roles`), `is_active`, `created_at`
3. **`user_site_assignments`**: `id`, `user_id` (FK -> `users`), `site_id` (FK -> `sites`), `assigned_at`
   - *Why?* Enforces site-level permissions so a Site Supervisor only accesses their assigned sites.

### Group B: Projects & Construction Sites
4. **`projects`**: `id`, `project_code` (unique), `name`, `project_type` (`residential`, `villa`, `bungalow`, `commercial`, `other`), `state`, `city`, `address`, `start_date`, `expected_end_date`, `actual_end_date`, `estimated_budget` (`NUMERIC(14,2)`), `status` (`planning`, `not_started`, `in_progress`, `on_hold`, `delayed`, `completed`, `cancelled`), `progress_percent`, `project_manager_id` (FK -> `users`), `description`, `created_at`
5. **`sites`**: `id`, `project_id` (FK -> `projects`), `site_code` (unique), `name`, `location_address`, `is_active`, `created_at`

### Group C: Material Master & Site Inventory
6. **`material_categories`**: `id`, `name` (e.g., Cement, Steel, Aggregates, Plumbing, Electrical), `description`
7. **`materials`**: `id`, `material_code` (unique), `name`, `category_id` (FK -> `material_categories`), `unit` (`bags`, `kg`, `tonnes`, `cft`, `cum`, `pieces`, `litres`, `units`), `specifications`, `is_active`
8. **`site_inventory`**: `id`, `site_id` (FK -> `sites`), `material_id` (FK -> `materials`), `available_qty` (`NUMERIC(12,3)`), `reserved_qty` (`NUMERIC(12,3)`), `damaged_qty` (`NUMERIC(12,3)`), `min_stock_level` (`NUMERIC(12,3)`), `storage_location`, `last_updated_at`
   - *Constraint:* Unique `(site_id, material_id)` pair.
9. **`inventory_transactions` (Immutable Ledger)**: `id`, `site_id` (FK -> `sites`), `material_id` (FK -> `materials`), `transaction_type` (`receipt`, `consumption`, `transfer_out`, `transfer_in`, `adjustment`, `return`, `damage`), `quantity_change` (`NUMERIC(12,3)`), `balance_after` (`NUMERIC(12,3)`), `reference_type` (`delivery`, `dpr`, `transfer`, `manual`), `reference_id`, `remarks`, `performed_by` (FK -> `users`), `created_at`

### Group D: Material Requests & Approvals
10. **`material_requests`**: `id`, `request_number` (unique, e.g., `MR-2026-0001`), `site_id` (FK -> `sites`), `requested_by` (FK -> `users`), `required_by_date`, `priority` (`low`, `medium`, `high`, `urgent`), `status` (`draft`, `submitted`, `under_review`, `partially_approved`, `approved`, `rejected`, `clarification_needed`, `fulfilled`), `purpose_notes`, `created_at`
11. **`material_request_items`**: `id`, `request_id` (FK -> `material_requests`), `material_id` (FK -> `materials`), `requested_qty` (`NUMERIC(12,3)`), `approved_qty` (`NUMERIC(12,3)`), `item_status`, `remarks`
12. **`approval_logs`**: `id`, `entity_type` (`material_request`, `purchase_order`, `expense`, `transfer`), `entity_id`, `action` (`approved`, `partially_approved`, `rejected`, `clarification_requested`), `acted_by` (FK -> `users`), `comments`, `created_at`

### Group E: Suppliers, Procurement & Deliveries
13. **`suppliers`**: `id`, `supplier_code`, `name`, `contact_person`, `phone`, `email`, `gst_number`, `address`, `is_active`
14. **`purchase_orders`**: `id`, `po_number` (unique), `supplier_id` (FK -> `suppliers`), `site_id` (FK -> `sites`), `material_request_id` (nullable FK), `status` (`draft`, `pending_approval`, `approved`, `dispatched`, `partially_delivered`, `delivered`, `cancelled`), `total_amount` (`NUMERIC(14,2)`), `created_by` (FK -> `users`), `approved_by` (FK -> `users`), `created_at`
15. **`purchase_order_items`**: `id`, `po_id` (FK -> `purchase_orders`), `material_id` (FK -> `materials`), `ordered_qty` (`NUMERIC(12,3)`), `unit_price` (`NUMERIC(12,2)`), `dispatched_qty` (`NUMERIC(12,3)`), `received_qty` (`NUMERIC(12,3)`)
16. **`deliveries`**: `id`, `delivery_number`, `po_id` (FK -> `purchase_orders`), `site_id` (FK -> `sites`), `challan_number`, `received_by` (FK -> `users`), `received_date`, `has_discrepancy` (Boolean), `discrepancy_notes`
17. **`delivery_items`**: `id`, `delivery_id` (FK -> `deliveries`), `po_item_id` (FK -> `purchase_order_items`), `material_id` (FK -> `materials`), `dispatched_qty`, `accepted_qty`, `damaged_qty`, `shortage_qty`, `remarks`

### Group F: Operations (DPR, Workforce, Expenses, Transfers, Audit)
18. **`material_transfers`**: `id`, `transfer_number`, `from_site_id`, `to_site_id`, `status` (`requested`, `approved`, `dispatched`, `received`, `rejected`), `requested_by`, `approved_by`, `created_at`
19. **`daily_progress_reports`**: `id`, `site_id`, `report_date`, `work_completed`, `work_planned`, `delays_or_issues`, `safety_notes`, `submitted_by`, `created_at`
20. **`workers`** & **`attendance`**: Tracks worker master details and daily site attendance + overtime.
21. **`site_expenses`**: `id`, `site_id`, `category`, `amount` (`NUMERIC(12,2)`), `expense_date`, `description`, `receipt_url`, `approval_status`, `submitted_by`, `approved_by`
22. **`documents`**, **`inspections`**, **`notifications`**, and **`audit_logs`**
