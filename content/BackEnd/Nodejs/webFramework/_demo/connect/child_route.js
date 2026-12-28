const connect = require('connect')
const http = require('node:http')

const router = connect()
const app = connect()

router.use('/child1', (req, res) => {
  res.end('<h1>child1</h1>')
})

router.use('/child2', (req, res) => {
  res.end('<h1>child2</h1>')
})

app.use('/foo', router)

http.createServer(app).listen(4300, '127.0.0.1')
