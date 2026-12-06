const { Router } = require("express");
const forecast = require("../domain/forecast");
const router = Router();
router.get("/", (_, response) => response.json(forecast.summary()));
module.exports = router;
