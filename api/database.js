import "dotenv/config";
import { Sequelize } from "sequelize";

const { DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT } = process.env;

// Sin .env no hay credenciales: se avisa aqui en vez de fallar despues con un error de conexion
if (!DB_NAME || !DB_USER || DB_PASSWORD === undefined) {
  throw new Error(
    "Faltan los datos de la base de datos. Copia api/.env.example como api/.env y completa los valores."
  );
}

// Configurar la conexion a la base de datos
export const sequelize = new Sequelize(DB_NAME, DB_USER, DB_PASSWORD, {
  host: DB_HOST || "localhost",
  port: Number(DB_PORT) || 5432,
  dialect: "postgres",
});