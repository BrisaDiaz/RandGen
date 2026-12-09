import csv
import io

from flask import Response, send_file


def export_numbers(
    numbers: list[float | int],
    file_format: str,
    file_name: str | None = "numbers",
    header: str | None = "Random",
) -> Response:
    buffer = io.BytesIO()

    if file_format == "csv":
        # We use StringIO temporarily for the writer of CSV
        text_buffer = io.StringIO()
        writer = csv.writer(text_buffer)

        # Write the header and data rows.
        writer.writerow([header])
        for num in numbers:
            writer.writerow([num])

        # Convert the text content to bytes in the output buffer.
        buffer.write(text_buffer.getvalue().encode("utf-8"))
        mimetype = "text/csv"
        extension = "csv"

    elif file_format == "txt":
        txt_lines = []
        for num in numbers:
            val = f"{num}".rstrip("0").rstrip(".") if isinstance(num, float) else str(num)
            txt_lines.append(val)

        txt_content = f"{header}\n" + "\n".join(txt_lines)
        buffer.write(txt_content.encode("utf-8"))
        mimetype = "text/plain"
        extension = "txt"

    else:
        raise ValueError("Unsupported format. Use 'csv' or 'txt'.")

    buffer.seek(0)
    return send_file(
        buffer,
        mimetype=mimetype,
        as_attachment=True,
        download_name=f"{file_name}.{extension}",
    )
