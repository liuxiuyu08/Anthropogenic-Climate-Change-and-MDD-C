# Fig. 4: food-group consumption forest plot.
suppressPackageStartupMessages(library(ggplot2))

read_plot_data <- function(input) {
  d <- read.csv(input, stringsAsFactors = FALSE)
  fields <- c("estimate_probability", "ci_low_probability", "ci_high_probability",
              "p_value", "baseline_proportion", "relative_change_percent")
  stopifnot(nrow(d) == 8L, all(c("food_group", fields) %in% names(d)),
            all(nzchar(d$food_group)), !anyDuplicated(d$food_group),
            all(vapply(d[fields], function(x) is.numeric(x) && all(is.finite(x)), logical(1))),
            all(d$p_value >= 0 & d$p_value <= 1),
            all(d$baseline_proportion >= 0 & d$baseline_proportion <= 1),
            all(d$ci_low_probability <= d$estimate_probability),
            all(d$estimate_probability <= d$ci_high_probability))
  d <- d[order(d$estimate_probability), ]
  d$row <- seq_len(nrow(d))
  d$effect_pp <- 100 * d$estimate_probability
  d$low_pp <- 100 * d$ci_low_probability
  d$high_pp <- 100 * d$ci_high_probability
  significant <- d$p_value < 0.05
  d$colour <- ifelse(!significant, "#999999",
                     ifelse(d$effect_pp < 0, "#F09148", "#1F4E79"))
  d$fill <- ifelse(significant, d$colour, "white")
  d$relative_label <- sprintf("%+.1f", d$relative_change_percent)
  d$baseline_label <- sprintf("%.1f", 100 * d$baseline_proportion)
  d
}

draw_fig4 <- function(d) {
  ggplot(d, aes(effect_pp, row)) +
    annotate("segment", x = 0, xend = 0, y = .66, yend = 8.40,
             linetype = "dashed", colour = "grey70", linewidth = .38) +
    geom_errorbar(aes(xmin = low_pp, xmax = high_pp, colour = colour),
                  orientation = "y", width = .15, linewidth = .68) +
    geom_point(aes(colour = colour, fill = fill), shape = 21, size = 3.5, stroke = .85) +
    scale_colour_identity() +
    scale_fill_identity() +
    geom_text(aes(label = food_group), x = -11.75, hjust = 0, size = 3.6, family = "Arial") +
    geom_text(aes(label = relative_label), x = 6.55, size = 3.6, family = "Arial") +
    geom_text(aes(label = baseline_label), x = 10.52, size = 3.6, family = "Arial") +
    annotate("text", x = c(6.55, 10.52), y = 8.76, family = "Arial", fontface = "bold",
             label = c("Relative\nchange (%)", "Baseline\nconsumption (%)"), size = 3.6) +
    annotate("segment", x = 4.83, xend = 12.54, y = 8.40, yend = 8.40,
             colour = "black", linewidth = .38) +
    scale_x_continuous(breaks = seq(-8, 4, 2), expand = expansion(0)) +
    scale_y_continuous(breaks = NULL, expand = expansion(0)) +
    coord_cartesian(xlim = c(-11.85, 12.58), ylim = c(.65, 9.08), clip = "off") +
    labs(x = "Change in consumption probability (percentage points)", y = NULL) +
    theme_minimal(base_family = "Arial") +
    theme(panel.grid = element_blank(),
          axis.line.x = element_line(colour = "black", linewidth = .38),
          axis.ticks.x = element_line(colour = "black", linewidth = .38),
          axis.ticks.length.x = grid::unit(1.5, "mm"),
          axis.text.x = element_text(size = 10.5, colour = "black"),
          axis.title.x = element_text(size = 12, face = "bold", margin = margin(t = 10)),
          plot.margin = margin(3, 5, 6, 6))
}

main <- function() {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) > 2L || any(args %in% c("-h", "--help"))) {
    cat("Usage: Rscript plot_fig4.R [input_csv] [output_directory]\n")
    return(invisible(NULL))
  }
  script <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1])
  root <- dirname(normalizePath(script))
  input <- if (length(args)) args[1] else file.path(root, "Fig4_plot_data.csv")
  out <- if (length(args) > 1L) args[2] else file.path(root, "output")
  plot <- draw_fig4(read_plot_data(input))
  dir.create(out, recursive = TRUE, showWarnings = FALSE)
  size <- c(695.407, 478.519) / 72
  ggsave(file.path(out, "Fig4.pdf"), plot, device = grDevices::cairo_pdf,
         width = size[1], height = size[2], bg = "white")
  ggsave(file.path(out, "Fig4.png"), plot, device = "png", type = "cairo",
         width = size[1], height = size[2], dpi = 600, bg = "white")
}

if (sys.nframe() == 0L) main()
