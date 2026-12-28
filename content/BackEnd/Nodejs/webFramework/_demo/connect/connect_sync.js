const connect = require('connect')
const app = connect()

app.use((req, res, next) => {
  console.log('->1 middleware')
  next()
  console.log('<-1 middleware after next')
})

app.use('/foo', (req, res) => {
  console.log('        ->foo middleware')
  res.end('foo')
})
app.use('/bar', (req, res) => {
  console.log('        ->bar middleware')
  res.end('bar')
})

app.listen(4300, '127.0.0.1')
