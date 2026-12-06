const express = require("express");
const forecasts = require("./transport/forecast-router");
const app = express();
app.use("/forecast", forecasts);
app.listen(process.env.PORT || 3000);
