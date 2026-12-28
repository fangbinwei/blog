const connect = require('connect')
const app = connect()

app.use((req, res, next) => {
  console.log('->1 middleware')
  next()
  console.log('<-1 middleware after next')
})

app.use((req, res) => {
  setTimeout(() => {
    console.log('        ->final middleware')
    res.end('hello')
  }, 100)
})

app.listen(4300, '127.0.0.1')
