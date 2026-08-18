## Write FastAPI endpoints with validation and logging
### endpoint POST "/travel/info"
#### request body with following fields
- country_from (string, required)<br>
- country_to (string, required)<br>
- iscapital (bool, required (true - a capital of the given countryTo should exist in a response, false - shouldn't exist))<br>
- isweather (bool, required (true - a string containing current values of temperature, humidity, condition, wind speed in the given countryTo should exist in a response, false - shouldn't exist))<br>
- iscurrency (bool, required (true - reponse should have fields related to currencies such as currencyCodeFrom, currencyCodeTo, currencyNameFrom, currencyNameTo, exchangeRate))
#### reponse body with following fields
- country_from (string, required)<br>
- country_to (string, required)<br>
- capital_to (string, optional (should exist only if iscapital in request is True, validation of it should be done in a middleware functionality))<br>
- weather (string, optional (should exist only if isweather in request is True, validation of it should be done in a middleware functionality))<br>
- currency_code_from (string with length 3 symbols, optional (should exist only if iscurrency in request is True, validation of it should be done in a middleware functionality) )
- currency_code_from (string with length 3 symbols, optional (should exist only if iscurrency in request is True, validation of it should be done in a middleware functionality) )
- currency_name_from (string , optional (should exist only if iscurrency in request is True, validation of it should be done in a middleware functionality) )
- currency_name_to (string , optional (should exist only if iscurrency in request is True, validation of it should be done in a middleware functionality) )
- exchange_rate (float , optional (should exist only if iscurrency in request is True, validation of it should be done in a middleware functionality) )
### endpoint GET "/travel/info"
#### reponse body with following fields
- country_from (string, required)<br>
- country_to (string, required)<br>
- capital_to (string, required)<br>
- weather (string, required)<br>
- currency_code_from (string with length 3 symbols, required )
- currency_code_from (string with length 3 symbols, required)
- currency_name_from (string , required)
- currency_name_to (string , required )
- exchange_rate (float , required )






