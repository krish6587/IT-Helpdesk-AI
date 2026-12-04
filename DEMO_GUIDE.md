# Local demonstration guide

Run the setup in [INSTALLATION.md](INSTALLATION.md). The existing development seed includes engineer `agent@company.com` with password `agent123` and employee `user@company.com` with password `user123`. Register a second employee for the grouping step.

## Attendance outage

1. As the engineer, open **Service Health** and select **Simulate attendance outage**. Confirm the action. Attendance starts returning HTTP 503 on the private demo network.
2. After three consecutive failed probes, open **Incidents** to see the active incident. Keep the failure enabled through additional probes and verify the service still has a single active incident.
3. As each employee, select **Employee Attendance** in **Service Health** and submit an impact report. Both reports should link to the same incident. Retry a report to verify the count does not increase.
4. As the engineer, select **Restore attendance**. Wait for a successful probe and view the verified recovery timestamp and check reference under **Incidents**.
5. Ask the assistant “Is the attendance service available?” to see the latest observed state and observation timestamp.

## Payment-order mismatch

1. As the engineer, open **Business Operations** and select **Simulate payment-order mismatch**. The synthetic payment succeeds and the order remains pending.
2. Wait for the 15-second grace period and the next reconciliation scan. Open the case and use its suggested **Explain recovery** prompt in the assistant to read the observed evidence.
3. Return to **Business Operations**, approve the recovery, then select **Execute and verify**. The case shows the confirmed order state and verification timestamp.
4. Use authenticated API documentation to repeat the same `PUT /api/business/recovery/{order_id}/execution` call. The verification timestamp should stay the same.

## Laptop request

Sign in as user@company.com with user123. Ask “I need a laptop for my new project” and reply “confirm laptop”. Open Approvals as manager@company.com with manager123. Approve the Engineering request. Under Service Requests as agent@company.com with agent123, select an available laptop and complete the request. Verify Assets and Notifications as the employee.

## Onboarding

As the manager, open Onboarding and enter the employee name, designation and joining date. Complete the manager approval with evidence. Switch to IT for the equipment, email, software and workspace checklist. The manager records orientation and IT verifies completion. Review the progress and history.

## Knowledge

Ask “How many annual leave days do Nexora employees get?” after uploading the Nexora leave guide. Verify 18 days and the source filename. Ask about an absent international travel reimbursement policy and check for a statement of uncertainty.

The [progress report](PROGRESS.md) tracks remaining acceptance demos and current validation evidence.
