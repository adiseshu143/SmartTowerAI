# SmartTower AI — Future Scope

1. **Real-Time BMS / IoT Streaming**: Connect MQTT, BACnet, or Modbus gateways to `/api/consumption/manual` or a dedicated streaming ingestion worker for sub-hourly 15-minute interval monitoring.
2. **Interactive Multi-User Authentication & RBAC**: Enable JWT login flows on top of the implemented `users` table and PBKDF2 password hashing for Facility Managers, Energy Auditors, and Executive Viewers.
3. **Measurement & Verification (IPMVP)**: Track pre- and post-intervention consumption baselines to convert estimated savings into verified financial ROI.
4. **Automated Weather & Tariff API Integration**: Pull live outdoor dry-bulb/wet-bulb forecasts and Time-of-Day (ToD) utility tariffs.
5. **Cloud Production Deployment**: Deploy PostgreSQL managed database, Render/Railway containerised FastAPI service with persistent S3 model artifact storage, and Vercel frontend hosting as outlined in `docs/deployment-guide.md`.
6. **Automated Alerting**: Email/Slack/Teams webhook notifications for critical overnight water spikes or off-hours HVAC operation.
