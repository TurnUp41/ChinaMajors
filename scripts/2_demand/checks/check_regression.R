# The regressions of step 3 once more, in R and straight from the CSV.
# Looks up every result in logs/compare.txt, where step 3 has written its own numbers.
# Run it from the main folder:  Rscript scripts/2_demand/checks/check_regression.R

rows <- read.csv("data/shandong_2020_2026.csv", fileEncoding = "UTF-8-BOM", colClasses = "character")
rows <- rows[rows$kind == "ordinary" & rows$rank_last_admitted != "", ]
rows$rank <- as.numeric(rows$rank_last_admitted)
rows$places <- as.numeric(rows$places)                      # empty in 2026

# A programme is one major at one university in one year. If it has several rows, the last rank counts.
key <- paste(rows$year, rows$university_code, rows$major_zh)
rows$places <- rowsum(rows$places, key)[key, 1]
rows <- rows[order(-rows$rank), ]
programmes <- rows[!duplicated(rows[c("year", "university_code", "major_zh")]), ]

since <- suppressWarnings(as.numeric(programmes$in_national_list_since_round))      # "2012 or before" becomes NA
programmes$new <- as.numeric(!is.na(since))
programmes$wave <- ifelse(is.na(since), "older",
                          ifelse(since <= 2016, "2012-2016", ifelse(since <= 2020, "2017-2020", "2021-2025")))
programmes$group <- paste(programmes$year, programmes$university_code, programmes$compared_in_class)

regression <- function(data, with_places = FALSE) {
  # only groups with new and older majors can say something about the difference
  share_new <- ave(data$new, data$group)
  data <- data[share_new > 0 & share_new < 1, ]

  # taking out the mean of every group does the same as one constant per group
  without_mean <- function(values) values - ave(values, data$group)
  y <- without_mean(log(data$rank))
  X <- cbind(without_mean(data$new), if (with_places) without_mean(log(data$places)))
  model <- lm.fit(X, y)

  # standard errors by university
  scores <- rowsum(X * model$residuals, data$university_code)
  n <- nrow(scores)
  bread <- solve(crossprod(X))
  error <- sqrt((bread %*% crossprod(scores) %*% bread * n / (n - 1))[1, 1])
  effect <- 100 * (exp(model$coefficients[1] + c(0, -1.96, 1.96) * error) - 1)
  sprintf("%+.1f%% (95%% range %+.1f%% to %+.1f%%), %d programmes, %d universities",
          effect[1], effect[2], effect[3], nrow(data), n)
}

before_2026 <- programmes[programmes$year < "2026", ]
wave <- function(name) regression(programmes[programmes$wave %in% c(name, "older"), ])
results <- c("all years" = regression(programmes),
             "2020 to 2025" = regression(before_2026),
             "2020 to 2025, same number of places" = regression(before_2026, with_places = TRUE),
             "joined the list 2012-2016" = wave("2012-2016"),
             "joined the list 2017-2020" = wave("2017-2020"),
             "joined the list 2021-2025" = wave("2021-2025"))

lines <- sprintf("  %s: %s", names(results), results)
same <- lines %in% readLines("logs/compare.txt", encoding = "UTF-8")
text <- c(sprintf("%d of %d regressions give the same numbers in R", sum(same), length(same)),
          sprintf("%s | %s", lines, ifelse(same, "same", "DIFFERENT")))
log <- file("logs/check_regression.txt", "wb")               # "wb" keeps the line ends the same on every computer
writeLines(text, log)
close(log)
cat(text, sep = "\n")
