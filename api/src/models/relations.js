import { Session } from "./sessionModel.js";
import { Translation } from "./translationModel.js";
import { SystemLog } from "./system-logsModel.js";

//Relaciones entre modelos

// Establecer la relacion entre Session y Translation
Session.hasMany(Translation, { foreignKey: "sessionId", as: "translations" });
// Establecer la relacion entre Translation y Session
Translation.belongsTo(Session, { foreignKey: "sessionId", as: "session" });

//Relacion entre session y systemLogs
Session.hasMany(SystemLog, { foreignKey: "sessionId", as: "system_logs" });
SystemLog.belongsTo(Session, { foreignKey: "sessionId", as: "session" });
