const connect = require('connect')
const http = require('node:http')
const compression = require('compression')
const bodyParser = require('body-parser')

const app = connect()
app.use(compression())
app.use(bodyParser.urlencoded({ extended: false }))
app.use((req, res) => {
  res.setHeader('Content-Type', 'text/plain')
  res.end('Hello from Connect!\n')
})

http.createServer(app).listen(4300, '127.0.0.1')
