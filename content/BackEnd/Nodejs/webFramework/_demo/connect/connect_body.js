const connect = require('connect')
const fs = require('node:fs')
const path = require('node:path')

const app = connect()

app.use((req, res, next) => {
  const type = (req.headers['content-type'] || '').split(';')[0]
  if (type !== 'application/json') return next()

  let data = ''
  req.setEncoding('utf8')
  req.on('data', (chunk) => {
    data += chunk
  })
  req.on('end', () => {
    try {
      req.body = JSON.parse(data)
    } catch {
      res.statusCode = 400
      return res.end('Invalid JSON')
    }
    next()
  })
})

app.use('/home', (req, res, next) => {
  res.setHeader('Content-Type', 'text/html; charset=utf-8')
  fs.createReadStream(path.join(__dirname, 'index.html')).on('error', next).pipe(res)
})

app.use('/foo', (req, res) => {
  if (!req.body) {
    res.statusCode = 400
    return res.end('Expected a JSON body')
  }
  console.log(req.body)
  res.setHeader('Content-Type', 'application/json')
  res.end(JSON.stringify({
    resFirstName: req.body.firstName,
    resLastName: req.body.lastName
  }))
})

app.listen(4301, '127.0.0.1')
